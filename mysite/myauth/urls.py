from django.contrib.auth.views import LoginView
from django.urls import path

from .views import (
    # login_view,
    # logout_view,
    LogoutView,
    AboutMeView,
    RegisterView,
    get_cookie_view,
    set_cookie_view,
    get_session_view,
    set_session_view,
    FooBarView,
    UsersListView,
    UserProfileView,
    HelloView,
)

app_name = "myauth"


urlpatterns = [
    # path("login/", login_view, name="login")
    path("login/",
         LoginView.as_view(
             template_name="myauth/login.html",
             redirect_authenticated_user=True
         ),
         name="login"),
    path("hello/", HelloView.as_view(), name="hello"),
    #path("logout/", logout_view, name="logout"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("userslist/", UsersListView.as_view(), name="userslist"),
    path("userslist/<int:pk>/", UserProfileView.as_view(), name="user_profile"),
    path("about-me/", AboutMeView.as_view(), name="about-me"),
    path("register/", RegisterView.as_view(), name="register"),
    path("cookie/get", get_cookie_view, name="cookie-get"),
    path("cookie/set", set_cookie_view, name="cookie-set"),
    path("session/get", get_session_view, name="session-get"),
    path("session/set", set_session_view, name="session-set"),

    path("foo-bar/", FooBarView.as_view(), name="foo-bar")
]
