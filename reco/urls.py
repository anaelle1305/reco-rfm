from django.urls import path
from .views import RecommendView
from .views import RecommendSimilarProductsView
from .views import LoginView
from rest_framework_simplejwt.views import TokenRefreshView
from .views import RFMDashboardKPIsView, RFMDashboardScores, RFMSegmentsToRelaunchView
from .views import BestSellerView
from .views import RFMView

urlpatterns = [
    path('login/', LoginView.as_view(), name='login'),
    path('rfm/dashboard/kpis/', RFMDashboardKPIsView.as_view(), name='rfm_kpis'),
    path('dashboard/scores/', RFMDashboardScores.as_view(), name='rfm-scores'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('recommendations/', RecommendView.as_view(), name='recommendations'),
    path('product-recommendations/', RecommendSimilarProductsView.as_view(), name='product-recommendations'),
    path('recommendations/best-sellers/', BestSellerView.as_view(), name='best_sellers'),
    path('rfm-segment/', RFMView.as_view(), name='rfm-segment'),
    path('dashboard/segments-a-relancer/', RFMSegmentsToRelaunchView.as_view(), name='segments_a_relancer'),
]
    
