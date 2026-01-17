import streamlit as st
import requests
import pandas as pd
import plotly.express as px

st.set_page_config(layout="wide")

st.markdown(
    """
    <style>
    /* Palette de couleurs professionnelle (gris et bleu foncé) */
    :root {
        --primary-dark: #2C3E50;     /* Bleu nuit très foncé pour les titres et accents forts */
        --secondary-grey: #6C7A89;   /* Gris-bleu moyen pour les sous-titres et les textes secondaires */
        --accent-teal: #16A085;      /* Vert d'eau/sarcelle pour les touches d'accentuation (boutons, métriques) */
        --background-light: #ECF0F1; /* Gris très clair pour le fond */
        --text-color: #34495E;       /* Gris foncé pour le texte principal */
        --sidebar-bg-color: #34495E; /* Couleur de fond de la barre latérale */
    }

    /* Style global de l'application */
    .stApp {
        background-color: var(--background-light);
        color: var(--text-color);
    }
    
    /* Styles pour la barre latérale */
    [data-testid="stSidebar"] {
        background-color: var(--sidebar-bg-color);
    }
    
    /* Styles pour les titres et le texte dans la barre latérale */
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] p, [data-testid="stSidebar"] .css-1l80tt3.e1ldq14b3 {
        color: white !important;
    }

    /* Styles pour les titres */
    h1, h2, h3, h4, h5, h6 {
        color: var(--primary-dark);
    }

    /* Style des boutons par défaut */
    div.stButton > button {
        background-color: var(--secondary-grey);
        color: white;
        font-weight: bold;
        border-radius: 5px;
        border: none;
        transition: background-color 0.3s;
    }
    div.stButton > button:hover {
        background-color: var(--accent-teal);
    }

    /* Classe pour le bouton actif */
    .stButton-active > button {
        background-color: var(--accent-teal);
        color: white;
        border: 1px solid var(--primary-dark);
    }

    /* Style des formulaires */
    div[data-testid="stForm"] {
        background-color: var(--background-light);
        padding: 20px;
        border-radius: 10px;
    }
    
    /* Style des métriques */
    [data-testid="stMetricValue"] {
        color: var(--accent-teal);
    }
    
    /* Styles pour les conteneurs d'infos */
    div.stAlert.info, div.stAlert.warning, div.stAlert.success {
        border-radius: 10px;
        padding: 15px;
        font-weight: bold;
    }
    
    /* Rendre les champs de saisie plus visibles */
    div[data-testid="stTextInput"] > div > div > input,
    div[data-testid="stTextInput"] > div > div > textarea {
        background-color: var(--background-light);
        border: 1px solid var(--text-color);
        border-radius: 5px;
    }
    </style>
    """,
    unsafe_allow_html=True
)

API_BASE_URL = "http://127.0.0.1:8000/api"

# --- FONCTIONS DE GESTION API ---

def login_user(username, password):
    try:
        response = requests.post(
            f"{API_BASE_URL}/login/",
            json={"username": username, "password": password}
        )
        response.raise_for_status()
        tokens = response.json()
        st.session_state.access_token = tokens.get('access')
        st.session_state.refresh_token = tokens.get('refresh')
        st.session_state.logged_in = True
        st.success("Connexion réussie !")
        return True
    except requests.exceptions.HTTPError:
        st.error("Nom d'utilisateur ou mot de passe incorrect.")
        return False
    except requests.exceptions.RequestException as e:
        st.error(f"Erreur de connexion à l'API : {e}")
        return False

def get_headers():
    if 'access_token' in st.session_state and st.session_state.access_token:
        return {"Authorization": f"Bearer {st.session_state.access_token}"}
    return {}

def accueil_page():
    st.markdown("<h1 style='text-align:center;'>Votre Partenaire en Recommandation</h1>", unsafe_allow_html=True)
    st.markdown("<h2 style='text-align:center;'>Découvrez des produits qui correspondent à vos besoins</h2>", unsafe_allow_html=True)
    
    col_intro = st.columns([1,2,1])[1]
    with col_intro:
        st.markdown(
            """
            <div style='text-align:center; margin-top: 2rem;'>
            <p>Notre système intelligent utilise des algorithmes d'apprentissage automatique pour analyser vos préférences et vous proposer une sélection de produits unique.</p>
            <p>Cliquez sur le bouton ci-dessous pour démarrer votre expérience personnalisée.</p>
            </div>
            """,
            unsafe_allow_html=True
        )
        
    st.markdown("<div style='display:flex; justify-content:center; margin-top: 3rem;'>", unsafe_allow_html=True)
    if st.button("Commencer l'expérience"):
        st.session_state.page = "Prediction"
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


def connexion_page():
    st.title("Connexion de l'équipe")
    st.write("Veuillez vous connecter pour accéder aux outils d'analyse RFM.")

    with st.form(key="login_form"):
        username = st.text_input("Nom d'utilisateur", key="username_input")
        password = st.text_input("Mot de passe", type="password", key="password_input")
        submit = st.form_submit_button("Se connecter")

    if submit:
        if login_user(username, password):
            st.session_state.page = "Data et Dashboard"
            st.rerun()

def data_and_dashboard_page():
    st.title("Tableau de Bord RFM")
    st.markdown("---")
    
    # Recherche détaillée d'un client 
    st.subheader("Rechercher un client")
    user_id = st.text_input("Entrez l'ID du client", key="client_search_input")
    if st.button("Rechercher"):
        try:
            # Appel direct à l'API RFMView
            response = requests.get(f"{API_BASE_URL}/rfm-segment/?user_id={user_id}", headers=get_headers())
            
            if response.status_code == 200:
                client_details = response.json()
                st.success("Client trouvé !")
                col_c1, col_c2 = st.columns(2)
                with col_c1:
                    st.metric("Récence", client_details.get("recence"))
                    st.metric("Fréquence", client_details.get("frequence"))
                    st.metric("Monétaire", client_details.get("monetaire"))
                    st.metric("Score RFM", client_details.get("rfm_score"))
                with col_c2:
                    st.info(f"**Segment :** {client_details.get('segment')}")
                    # Les champs stratégie, levier, et message proviennent maintenant directement de l'API
                    st.info(f"**Stratégie :** {client_details.get('strategie')}")
                    st.warning(f"**Levier :** {client_details.get('levier')}")
                    st.success(f"**Message :** {client_details.get('message')}")
            elif response.status_code == 404:
                st.warning("Client non trouvé. Veuillez vérifier l'ID ou le client n'est pas dans le système RFM.")
            else:
                st.error("Une erreur s'est produite lors de la recherche du client.")
        except requests.exceptions.RequestException as e:
            st.error(f"Erreur de connexion à l'API : {e}")
    
    st.markdown("---")

    # Vue d'ensemble (KPIs simplifiés)
    st.subheader("Performance Globale")
    try:
        kpis_data = requests.get(f"{API_BASE_URL}/rfm/dashboard/kpis/", headers=get_headers()).json()
        
        # Assurez-vous que le dictionnaire average_basket_by_segment existe, sinon initialisez-le
        average_basket_by_segment = kpis_data.get("average_basket_by_segment", {})

        col1, col2 = st.columns(2)
        with col1: 
            st.metric("Total Clients", kpis_data.get("total_clients", 0))
        
        # Préparez la liste des segments, en ajoutant 'Global' en premier
        segments_list = ["Global"] + list(average_basket_by_segment.keys())

        selected_segment = st.selectbox(
            "Sélectionnez un segment pour voir le panier moyen :",
            segments_list
        )
        
        panier_moyen = 0
        if selected_segment == "Global":
            panier_moyen = kpis_data.get("average_basket", 0)
        else:
            panier_moyen = average_basket_by_segment.get(selected_segment, 0) # Assurez-vous d'avoir une valeur par défaut
        
        with col2: 
            st.metric(f"Panier Moyen ({selected_segment})", f"{panier_moyen:.2f} FCFA")
        
    except requests.exceptions.RequestException as e:
        st.error(f"Erreur de récupération des KPIs : {e}")

    st.markdown("---")
    
    # Affichage des segments et effectifs sous forme de liste déroulante
    st.subheader("Segments RFM et Effectifs")
    try:
        segments_count = requests.get(f"{API_BASE_URL}/rfm/dashboard/kpis/", headers=get_headers()).json().get("segments_count", {})
        if segments_count:
            df_segments_table = pd.DataFrame(list(segments_count.items()), columns=['Segment', 'Nombre de clients'])
            
            with st.expander("Cliquez pour voir la liste des segments"):
                st.dataframe(df_segments_table, use_container_width=True)
            
            # Graphique de répartition des clients
            st.markdown("---")
            st.subheader("Répartition des clients par segment")
            fig_pie = px.pie(df_segments_table, values='Nombre de clients', names='Segment', title="Répartition des clients")
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.warning("Aucune donnée de segmentation disponible.")
    except Exception as e:
        st.error(f"Erreur lors de la récupération des données de segmentation : {e}")

    # Graphique de récence, fréquence et monétaire
    st.markdown("---")
    st.subheader("Scores RFM moyens par segment")
    try:
        rfm_scores_data = requests.get(f"{API_BASE_URL}/rfm/dashboard/scores/", headers=get_headers()).json()
        if rfm_scores_data:
            df_scores = pd.DataFrame(rfm_scores_data).T.reset_index()
            df_scores.columns = ['Segment', 'Recence', 'Frequence', 'Monetaire']
            fig_bar = px.bar(df_scores, x='Segment', y=['Recence', 'Frequence', 'Monetaire'], barmode='group', title="Scores moyens")
            st.plotly_chart(fig_bar, use_container_width=True)
    except Exception as e:
        st.warning("Impossible d'afficher le graphique des scores RFM.")


def prediction_page():
    st.title("Système de Recommandation")
    tab1, tab2, tab3 = st.tabs(["Recommandation client", "Produits similaires", "Best Sellers"])

    with tab1:
        st.header("Recommandation pour un client")
        user_id = st.text_input("Veuillez saisir votre identifiant", key="client_reco_input")
        if st.button("Générer recommandations", key="reco_client_button"):
            if user_id:
                try:
                    data = requests.get(f"{API_BASE_URL}/recommendations/?user_id={user_id}", headers=get_headers()).json()
                    if data and data.get("recommendations"):
                        st.dataframe(pd.DataFrame(data["recommendations"]))
                    else:
                        st.warning("Aucune recommandation trouvée pour cet identifiant.")
                except requests.exceptions.RequestException:
                    st.error("Erreur de connexion à l'API.")

    with tab2:
        st.header("Produits similaires")
        sku = st.text_input("ID produit", key="produit_reco_input")
        if st.button("Trouver produits similaires", key="reco_produit_button"):
            if sku:
                try:
                    data = requests.get(f"{API_BASE_URL}/product-recommendations/?sku={sku}", headers=get_headers()).json()
                    if data and data.get("recommandations"):
                        st.dataframe(pd.DataFrame(data["recommandations"]))
                    else:
                        st.warning("Aucun produit similaire trouvé.")
                except requests.exceptions.RequestException:
                    st.error("Erreur de connexion à l'API.")

    with tab3:
        st.header("Best Sellers")
        st.info("Top des produits les plus vendus. Aucun identifiant n'est requis.")
        if st.button("Afficher les Best Sellers"):
            try:
                best_sellers = requests.get(f"{API_BASE_URL}/recommendations/best-sellers/").json().get('best_sellers')
                if best_sellers:
                    st.dataframe(pd.DataFrame(best_sellers))
                else:
                    st.warning("Impossible de récupérer les best sellers.")
            except requests.exceptions.RequestException:
                st.error("Erreur de connexion à l'API.")


def a_propos_page():
    st.title("À propos du système")

    st.subheader("Informations sur le projet")
    st.markdown(
        """
        <p style='font-size: 1.1rem; line-height: 1.6;'>
        Ce système est une solution analytique innovante conçue pour optimiser les stratégies marketing et commerciales. Il combine deux approches puissantes : la <strong>segmentation client RFM</strong> (Récence, Fréquence, Monétaire) et un <strong>système de recommandation</strong> de produits basé sur l'apprentissage automatique.
        </p>
        <p style='font-size: 1.1rem; line-height: 1.6;'>
        Notre objectif est de fournir aux équipes marketing et aux chefs de produits une compréhension approfondie de leur clientèle, leur permettant de créer des campagnes ciblées, de fidéliser les clients les plus précieux et d'augmenter la valeur de chaque interaction.
        </p>
        """,
        unsafe_allow_html=True
    )
    
    st.markdown("---")

    st.subheader("Détails du projet")
    st.markdown(
        """
        <p style='font-size: 1.1rem; line-height: 1.6;'>
        <strong>Développement :</strong> Projet de soutenance Bachelor - Keyce informatique
        </p>
        <p style='font-size: 1.1rem; line-height: 1.6;'>
        <strong>Chef de projet :</strong> Mpacko Dissake Allegra
        </p>
        """,
        unsafe_allow_html=True
    )

# --- GESTION DE LA NAVIGATION ET DE L'ÉTAT DE LA SESSION ---

if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'page' not in st.session_state:
    st.session_state.page = "Accueil"

with st.sidebar:
    st.header("Navigation")

    pages = {
        "Accueil": "🏠",
        "Data et Dashboard": "📊",
        "Prediction": "✨",
        "À propos du système": "ℹ️"
    }

    pages_publiques = ["Accueil", "Prediction", "À propos du système"]

    if not st.session_state.logged_in:
        for page_name, icon in pages.items():
            if page_name in pages_publiques:
                st.button(f"{icon} {page_name}", key=f"nav_button_{page_name}")
                if st.session_state.get(f"nav_button_{page_name}"):
                    st.session_state.page = page_name
                    st.rerun()

        st.markdown("---")
        st.button("Connexion", key="nav_login")
        if st.session_state.get("nav_login"):
            st.session_state.page = "Connexion"
            st.rerun()

    else:
        for page_name, icon in pages.items():
            st.button(f"{icon} {page_name}", key=f"nav_button_{page_name}")
            if st.session_state.get(f"nav_button_{page_name}"):
                st.session_state.page = page_name
                st.rerun()
        
        st.markdown("---")
        st.button("Se déconnecter", key="nav_logout")
        if st.session_state.get("nav_logout"):
            st.session_state.logged_in = False
            st.session_state.page = "Accueil"
            st.rerun()

if st.session_state.page == "Accueil":
    accueil_page()
elif st.session_state.page == "Connexion":
    connexion_page()
elif st.session_state.page == "Prediction":
    prediction_page()
elif st.session_state.page == "À propos du système":
    a_propos_page()
elif st.session_state.page == "Data et Dashboard" and st.session_state.logged_in:
    data_and_dashboard_page()
else:
    st.warning("Veuillez vous connecter pour accéder au Dashboard RFM.")
    connexion_page()