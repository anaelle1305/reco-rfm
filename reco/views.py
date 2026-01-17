from rest_framework.views import APIView
from rest_framework.response import Response
from django.http import JsonResponse
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from .models import Commande
from .models import algo, produits_info
from prometheus_client import Counter
from rest_framework.decorators import api_view, permission_classes
from rest_framework import status
from .models import ClientRFM
import html
import pandas as pd
from pathlib import Path
import joblib
from django.db.models import Count, F
from django.db.models import Avg

class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        """
        Authentification utilisateur et génération de token JWT
        """
        username = request.data.get("username")
        password = request.data.get("password")

        if not username or not password:
            return Response(
                {"error": "Veuillez fournir username et password"},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = authenticate(username=username, password=password)
        if user is not None:
            refresh = RefreshToken.for_user(user)
            return Response({
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            })
        else:
            return Response(
                {"error": "Nom d'utilisateur ou mot de passe incorrect"},
                status=status.HTTP_401_UNAUTHORIZED
            )

SIMILAR_ITEMS_PATH = Path(__file__).resolve().parent / "model" / "similar_items_knn.joblib"
PRODUCT_INFO_PATH = Path(__file__).resolve().parent / "model" / "produits_info.pkl"

similar_items = joblib.load(SIMILAR_ITEMS_PATH)
produits_info = joblib.load(PRODUCT_INFO_PATH)


reco_counter = Counter('recommendation_requests', 'Nombre de requêtes de recommandations')


class RecommendView(APIView):
    permission_classes = [AllowAny]
    """
    Recommandations personnalisées pour un utilisateur
    Endpoint : /api/recommendations/?user_id=<ID>
    """
    def get(self, request):
        reco_counter.inc()
        user_id = request.query_params.get("user_id")
        k = int(request.query_params.get("top_k", 5))

        if not user_id:
            return Response({"detail": "user_id manquant"}, status=status.HTTP_400_BAD_REQUEST)

        if user_id not in algo.trainset._raw2inner_id_users:
            return Response({"user_id": user_id, "recommendations": []}, status=status.HTTP_200_OK)

        inner_uid = algo.trainset.to_inner_uid(user_id)
        seen = set(j for j, _ in algo.trainset.ur[inner_uid])
        all_items = algo.trainset.all_items()

        anti_testset = [
            (user_id, algo.trainset.to_raw_iid(i), 0)
            for i in all_items if i not in seen
        ]

        preds = algo.test(anti_testset)
        top_preds = sorted(preds, key=lambda x: x.est, reverse=True)[:k]

        recommendations = []
        for p in top_preds:
            sku = p.iid
            info = produits_info.get(sku, {})

            produit_title = html.unescape(info.get("produit_title", "Nom inconnu"))
            prix_unitaire = html.unescape(str(info.get("prix_unitaire", "NC")))

            recommendations.append({
                "sku": sku,
                "produit_title": produit_title,
                "prix_unitaire": prix_unitaire,
                "score": round(p.est, 3)
            })

        return Response({
            "user_id": user_id,
            "recommendations": recommendations
        })


    def recommander_produits(request):
        return JsonResponse({"message": "fonction recommander_produits OK"})

class RecommendSimilarProductsView(APIView):
    permission_classes = [AllowAny]
    def get(self, request):
        sku = request.query_params.get("sku")
        k = int(request.query_params.get("top_k", 5))

        if not sku:
            return Response({"detail": "sku manquant"}, status=status.HTTP_400_BAD_REQUEST)

        # Vérifie si la variable `similar_items` existe
        if 'similar_items' not in globals() or sku not in similar_items:
            return Response({"detail": "Produit inconnu ou non trouvé"}, status=status.HTTP_404_NOT_FOUND)

        similar_skus = similar_items[sku][:k]

        recommandations = []
        
        for sim in similar_skus:
            # Gère les deux formats possibles : (sku, score) ou simplement sku
            if isinstance(sim, tuple):
                sim_sku = sim[0]
            else:
                sim_sku = sim

            # Ajoute uniquement le SKU à la liste des recommandations
            recommandations.append({"sku": sim_sku})
            
        return Response({
            "produit_recherché": sku,
            "recommandations": recommandations
        })

class BestSellerView(APIView):
    permission_classes = [AllowAny]
    """
    Affiche la liste des produits les plus vendus.
    Endpoint : /api/recommendations/best-sellers/
    """
    def get(self, request):
        try:
            top_k = int(request.query_params.get("top_k", 5))

            best_sellers = (
                Commande.objects
                .values('produit_sku')
                .annotate(
                    score=Count('no_command'),
                    produit_title=F('produit_title'),
                    prix_unitaire=F('prix_unitaire')
                )
                .order_by('-score')[:top_k]
            )

            result = [
                {
                    "sku": item["produit_sku"],
                    "produit_title": item["produit_title"],
                    "prix_unitaire": item["prix_unitaire"]
                }
                for item in best_sellers
            ]

            return Response({"best_sellers": result}, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RFMView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_id = request.query_params.get("user_id")

        if not user_id:
            return Response(
                {"detail": "L'identifiant du client (user_id) est manquant."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # 1. Récupérer les données du client dans la base de données
            client = ClientRFM.objects.get(customer_id=user_id)

            # 2. Charger le fichier marketing.csv
            try:
                playbook = pd.read_csv("marketing.csv")
            except FileNotFoundError:
                return Response(
                    {"detail": "Fichier marketing.csv introuvable."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

            # 3. Préparer les données pour la fusion (normalisation des segments)
            def clean_string(s):
                return str(s).strip().lower() if pd.notna(s) else ""

            client_df = pd.DataFrame([{
                "customer_id": client.customer_id,
                "recence": client.recence,
                "frequence": client.frequence,
                "monetaire": client.monetaire,
                "rfm_score": client.rfm_score,
                "segment": client.segment,
                "segment_norm": clean_string(client.segment),
            }])

            # Assurez-vous que les colonnes de votre fichier CSV correspondent à ces noms
            playbook["segment_norm"] = playbook["Segment"].apply(clean_string)

            # 4. Effectuer la fusion des données
            merged_df = pd.merge(
                client_df,
                playbook[["segment_norm", "Stratégie", "Levier", "Message"]],
                on="segment_norm",
                how="left"
            )

            # 5. Récupérer la ligne fusionnée
            row = merged_df.iloc[0]

            # 6. Construire et envoyer la réponse
            return Response({
                "user_id": row["customer_id"],
                "recence": row["recence"],
                "frequence": row["frequence"],
                "monetaire": row["monetaire"],
                "rfm_score": row["rfm_score"],
                "segment": row["segment"],
                "strategie": row.get("Stratégie"),
                "levier": row.get("Levier"),
                "message": row.get("Message"),
            })

        except ClientRFM.DoesNotExist:
            return Response(
                {"detail": "Client non trouvé."},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
class RFMDashboardKPIsView(APIView):
    def get(self, request):
        try:
            total_clients = ClientRFM.objects.count()
            average_basket = Commande.objects.aggregate(avg_price=Avg('prix_total'))['avg_price']
            
            average_basket_by_segment = {}
            segments = ClientRFM.objects.values('segment').distinct()
            for seg in segments:
                segment_name = seg['segment']
                clients_in_segment = ClientRFM.objects.filter(segment=segment_name).values('customer_id')
                avg_basket_seg = Commande.objects.filter(customer_id__in=clients_in_segment).aggregate(avg_price=Avg('prix_total'))['avg_price']
                average_basket_by_segment[segment_name] = avg_basket_seg if avg_basket_seg else 0

            return Response({
                "total_clients": total_clients,
                "average_basket": average_basket,
                "segments_count": dict(ClientRFM.objects.values('segment').annotate(count=Count('segment')).order_by('-count').values_list('segment', 'count')),
                "average_basket_by_segment": average_basket_by_segment,
            })
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RFMDashboardScores(APIView):
    """
    Retourne les scores RFM moyens (Récence, Fréquence, Monétaire)
    pour chaque segment de client.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request) -> Response:
        """
        Récupère et calcule les scores RFM moyens par segment.
        """
        # Exécution de la requête sur la base de données en une seule étape
        # pour regrouper les clients par segment et calculer les moyennes.
        segments_data = ClientRFM.objects.values('segment').annotate(
            average_recence=Avg('recence'),
            average_frequence=Avg('frequence'),
            average_monetaire=Avg('monetaire')
        )
        
        # Formatage des données dans un dictionnaire plus facile à consommer
        # par une application frontend.
        rfm_scores = {
            item['segment']: {
                "Recence": item['average_recence'],
                "Frequence": item['average_frequence'],
                "Monetaire": item['average_monetaire']
            }
            for item in segments_data
        }
        
        return Response(rfm_scores)

class RFMSegmentsToRelaunchView(APIView):
    def get(self, request):
        try:
            # Définir les noms des segments que vous voulez regrouper
            segments_a_relancer = [
                "À surveiller",
                "Potentiel loyaliste",
                "À ne pas perdre",
                "Hibernant"
            ]
            
            # Récupérer tous les segments avec leur effectif
            segments_data = dict(ClientRFM.objects.values('segment').annotate(count=Count('segment')).values_list('segment', 'count'))

            # Calculer l'effectif total des segments à relancer
            total_a_relancer = sum(segments_data.get(seg, 0) for seg in segments_a_relancer)
            
            # Créer un dictionnaire pour le graphique en camembert
            pie_chart_data = {
                "segments": [
                    "Segments à Relancer",
                    "Autres Segments"
                ],
                "data": [
                    total_a_relancer,
                    ClientRFM.objects.count() - total_a_relancer
                ]
            }

            return Response(pie_chart_data, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


import re
class ClientRFMDetails(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_id = request.query_params.get("user_id")

        if not user_id:
            return Response(
                {"detail": "L'identifiant du client (user_id) est manquant."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Récupérer le client dans la base
            client = ClientRFM.objects.get(customer_id=user_id)

            # Charger le marketing playbook
            try:
                playbook = pd.read_csv("marketing.csv")
            except FileNotFoundError:
                return Response(
                    {"detail": "Fichier marketing.csv introuvable."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

            # Normaliser les segments (côté client et côté marketing)
            def clean_string(s):
                if pd.isna(s):
                    return ""
                return str(s).strip().lower()

            client_segment = clean_string(client.segment)
            playbook["segment_norm"] = playbook["Segment"].apply(clean_string)

            # Fusionner client avec marketing sur segment
            client_df = pd.DataFrame([{
                "customer_id": client.customer_id,
                "recence": client.recence,
                "frequence": client.frequence,
                "monetaire": client.monetaire,
                "rfm_score": client.rfm_score,
                "segment": client.segment,
                "segment_norm": client_segment,
            }])

            merged = pd.merge(
                client_df,
                playbook[["segment_norm", "Strategie", "Levier", "Message"]],
                on="segment_norm",
                how="left"
            )

            row = merged.iloc[0]

            return Response({
                "customer_id": row["customer_id"],
                "recence": row["recence"],
                "frequence": row["frequence"],
                "monetaire": row["monetaire"],
                "rfm_score": row["rfm_score"],
                "segment": row["segment"],
                "strategie": row.get("Strategie"),
                "levier": row.get("Levier"),
                "message": row.get("Message"),
            })

        except ClientRFM.DoesNotExist:
            return Response(
                {"detail": "Client non trouvé."},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )