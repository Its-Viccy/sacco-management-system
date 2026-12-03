from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register_chama, name='register_chama'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('', views.member_list, name='member_list'),
    path('add/', views.add_member, name='add_member'),
]