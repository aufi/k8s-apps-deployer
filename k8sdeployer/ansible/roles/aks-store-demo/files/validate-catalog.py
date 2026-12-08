"""Verify that the internal Azure load balancer serves the product catalog."""

import json
import sys
from http.client import HTTPException
from time import sleep
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


HTTP = build_opener(ProxyHandler({}), NoRedirect())


def validate(url):
    for attempt in range(12):
        try:
            with HTTP.open(url, timeout=5) as response:
                if response.status != 200:
                    raise ValueError(f"Expected HTTP 200, got {response.status}")
                products = json.load(response)
            if not isinstance(products, list) or not products:
                raise ValueError("Catalog is empty or invalid")
        except (HTTPException, URLError, TimeoutError, ValueError) as error:
            if attempt == 11:
                sys.exit(f"Could not read the catalog at {url}: {error}")
            sleep(5)
        else:
            print(f"Verified catalog at {url}: {len(products)} products")
            return


if __name__ == "__main__":
    validate(sys.argv[1])
