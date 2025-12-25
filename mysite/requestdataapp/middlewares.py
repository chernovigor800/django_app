import time
from django.core.cache import cache
from django.http import HttpRequest, HttpResponse


def set_useragent_on_request_middleware(get_response):

    print("initial call")

    def middleware(request: HttpRequest):
        print("before get response")
        request.user_agent = request.META["HTTP_USER_AGENT"]
        response = get_response(request)
        print("after get response")
        return response

    return middleware


class CountRequestMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.requests_count = 0
        self.responses_count = 0
        self.exceptions_count = 0

    def __call__(self, request: HttpRequest):
        self.requests_count += 1
        print("requests count", self.requests_count)
        response = self.get_response(request)
        self.responses_count += 1
        print("responses count", self.responses_count)
        return response

    def process_exception(self, request: HttpRequest, exception: Exception):
        self.exceptions_count += 1
        print("got", self.exceptions_count, "exceptions so far")


class ThrottlingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.throttle_limit = 15  # запросы в минуту
        self.window = 60  # секунды

    def __call__(self, request: HttpRequest):
        ip = self._get_client_ip(request)
        cache_key = f"throttle_{ip}"

        now = time.time()
        requests = cache.get(cache_key, [])

        requests = [t for t in requests if now - t < self.window]

        if len(requests) >= self.throttle_limit:
            return HttpResponse(
                f"Извините, лимит {self.throttle_limit} запросов в минуту превышен.",
                status=429,
                reason="too many requests to path"
            )

        requests.append(now)
        cache.set(cache_key, requests, self.window)

        response = self.get_response(request)
        return response

    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


