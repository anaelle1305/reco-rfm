from django.db import models, connection
from django.conf import settings
from pathlib import Path
import joblib
import pandas as pd


MODEL_PATH = Path(settings.BASE_DIR) / "model" / "svd_model.pkl"


class Produit(models.Model):
    produit_sku = models.CharField(max_length=100, primary_key=True)
    produit_title = models.CharField(max_length=255)
    prix_unitaire = models.FloatField()

    def __str__(self):
        
        return f"{self.produit_sku} - {self.produit_title}"





MODEL_PATH = Path(__file__).resolve().parent / "model" / "reco_model_surprise.joblib"

algo = joblib.load(MODEL_PATH)

PRODUITS_DICT_PATH = Path("produits_info.plk")

try:
    algo = joblib.load(MODEL_PATH)
except FileNotFoundError:
    raise RuntimeError(f"Modèle non trouvé à {MODEL_PATH}")



df = pd.read_excel("Telephone1.xlsx") 

produits_info = (
    df[["Produit Sku", "Produit Title", "Prix Unitaire"]]
    .drop_duplicates("Produit Sku")
    .set_index("Produit Sku")
    .to_dict(orient="index")
)




class Commande(models.Model):
    date_commande = models.DateField()
    no_command = models.CharField(max_length=100)
    status = models.CharField(max_length=100)
    produit_title = models.TextField()
    produit_sku = models.CharField(max_length=100)
    qte = models.FloatField()
    methode_livraison = models.CharField(max_length=100)
    prix_unitaire = models.FloatField()
    prix_total = models.FloatField()
    prix_reviends = models.FloatField()
    marge = models.FloatField()
    ville = models.CharField(max_length=100)
    marque = models.CharField(max_length=100)
    customer_id = models.CharField(max_length=100)

    class Meta:
        db_table = "commandes"
        managed = False  

class ClientRFM(models.Model):
    customer_id = models.CharField(max_length=100, primary_key=True, db_column="Customer ID")
    recence = models.IntegerField(db_column="Recence")
    frequence = models.IntegerField(db_column="Frequence")
    monetaire = models.FloatField(db_column="Monetaire")
    r_score = models.IntegerField(db_column="R_Score")
    f_score = models.IntegerField(db_column="F_Score")
    m_score = models.IntegerField(db_column="M_Score")
    rfm_score = models.CharField(max_length=10, db_column="RFM_Score")  #
    segment = models.CharField(max_length=50, db_column="Segment")

    class Meta:
        db_table = "rfm_table"   
        managed = False



