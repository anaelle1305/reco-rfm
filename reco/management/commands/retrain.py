from django.core.management.base import BaseCommand
import pandas as pd
import joblib
from surprise import SVD, Dataset, Reader
from sqlalchemy import create_engine
from pathlib import Path
from decouple import config
from urllib.parse import quote_plus

DB_NAME = config("DB_NAME")
DB_USER = config("DB_USER")
DB_PASSWORD = quote_plus(config("DB_PASSWORD"))
DB_HOST = config("DB_HOST")


class Command(BaseCommand):
    help = 'Réentraîne le modèle de recommandation SVD à partir de PostgreSQL'

    def handle(self, *args, **kwargs):

        db_url = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:5432/{DB_NAME}"
        engine = create_engine(db_url)

        query = """
        SELECT "customer_id" as customer_id, "produit_sku" as produit_sku, "qte" as qte
        FROM commandes
        WHERE "qte" > 0;
        """
        df = pd.read_sql(query, engine)

        if df.empty:
            self.stdout.write(self.style.WARNING("Aucune donnée trouvée."))
            return

        reader = Reader(rating_scale=(1, df["qte"].max()))
        data = Dataset.load_from_df(df[["customer_id", "produit_sku", "qte"]], reader)
        trainset = data.build_full_trainset()
        model = SVD()
        model.fit(trainset)

        Path("model").mkdir(exist_ok=True)
        joblib.dump(model, "model/svd_model.pkl")

        self.stdout.write(self.style.SUCCESS("Modèle SVD réentraîné et sauvegardé avec succès."))
