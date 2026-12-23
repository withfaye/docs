"""Generate the code panel on the right of each guide page.

Usage, from the repo root:
    python3 scripts/code-samples.py

Each API request is written in cURL, JavaScript, Node.js, Python, Ruby, PHP, Java, and Go, followed by its
success response and the error responses the API returns for it. Responses come from the
Partner API code in ../empanda-partner-api: check status codes and messages there before you
change them.

The script rewrites everything from the page's <Panel> (or <RequestExample>) to the end of the
file. Edit the samples here, never in the pages.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://partnerapi.fayehq.com"
LANGS = ["cURL", "JavaScript", "Node.js", "Python", "Ruby", "PHP", "Java", "Go"]
FENCE = {"cURL": "bash", "JavaScript": "javascript", "Node.js": "javascript", "Python": "python", "Ruby": "ruby", "PHP": "php", "Java": "java", "Go": "go"}


# ---------------------------------------------------------------------------
# Literal formatters
# ---------------------------------------------------------------------------

def js_lit(v, ind=0):
    return json.dumps(v, indent=2).replace("\n", "\n" + " " * ind)


def py_lit(v, ind=0):
    pad, inner = " " * ind, " " * (ind + 4)
    if isinstance(v, dict):
        if not v:
            return "{}"
        items = [f'{inner}"{k}": {py_lit(x, ind + 4)},' for k, x in v.items()]
        return "{\n" + "\n".join(items) + f"\n{pad}}}"
    if isinstance(v, list):
        if not v:
            return "[]"
        items = [f"{inner}{py_lit(x, ind + 4)}," for x in v]
        return "[\n" + "\n".join(items) + f"\n{pad}]"
    if v is True:
        return "True"
    if v is False:
        return "False"
    if v is None:
        return "None"
    return json.dumps(v)


def rb_lit(v, ind=0):
    pad, inner = " " * ind, " " * (ind + 2)
    if isinstance(v, dict):
        if not v:
            return "{}"
        items = [f'{inner}"{k}" => {rb_lit(x, ind + 2)},' for k, x in v.items()]
        return "{\n" + "\n".join(items) + f"\n{pad}}}"
    if isinstance(v, list):
        if not v:
            return "[]"
        items = [f"{inner}{rb_lit(x, ind + 2)}," for x in v]
        return "[\n" + "\n".join(items) + f"\n{pad}]"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if v is None:
        return "nil"
    return json.dumps(v)


def php_lit(v, ind=0):
    pad, inner = " " * ind, " " * (ind + 4)
    if isinstance(v, dict):
        if not v:
            return "new \\stdClass()"
        items = [f"{inner}'{k}' => {php_lit(x, ind + 4)}," for k, x in v.items()]
        return "[\n" + "\n".join(items) + f"\n{pad}]"
    if isinstance(v, list):
        if not v:
            return "[]"
        items = [f"{inner}{php_lit(x, ind + 4)}," for x in v]
        return "[\n" + "\n".join(items) + f"\n{pad}]"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if v is None:
        return "null"
    if isinstance(v, str):
        return "'" + v.replace("\\", "\\\\").replace("'", "\\'") + "'"
    return json.dumps(v)


def indent(text, n):
    return "\n".join((" " * n + line) if line else line for line in text.split("\n"))


# ---------------------------------------------------------------------------
# Request samples
# ---------------------------------------------------------------------------

def request_samples(method, path, body=None):
    url = BASE_URL + path
    out = {}

    # cURL
    lines = [f'curl{" -X " + method if method != "GET" else ""} "{url}"',
             '  -H "Authorization: Bearer $FAYE_API_TOKEN"',
             '  -H "Content-Type: application/json"']
    if body is not None:
        lines.append("  -d '" + json.dumps(body, indent=2).replace("\n", "\n  ") + "'")
    out["cURL"] = " \\\n".join(lines)

    # JavaScript (Node.js 18+)
    opts = [f'  method: "{method}",',
            "  headers: {",
            "    Authorization: `Bearer ${process.env.FAYE_API_TOKEN}`,",
            '    "Content-Type": "application/json",',
            "  },"]
    if body is not None:
        opts.append(f"  body: JSON.stringify({js_lit(body, 2)}),")
    out["JavaScript"] = (f'const response = await fetch("{url}", {{\n' + "\n".join(opts) + "\n});\n\n"
                         "const data = await response.json();")

    # Node.js (axios)
    headers = ("  headers: {\n    Authorization: `Bearer ${process.env.FAYE_API_TOKEN}`,\n"
               '    "Content-Type": "application/json",\n  },')
    if method == "GET":
        call = f'axios.get("{url}", {{\n{headers}\n}})'
    elif method == "DELETE":
        call = f'axios.delete("{url}", {{\n{headers}\n  data: {js_lit(body, 2)},\n}})'
    else:
        call = (f'axios.{method.lower()}(\n  "{url}",\n  {js_lit(body, 2)},\n  {{\n'
                + indent(headers, 2) + "\n  },\n)")
    out["Node.js"] = f'import axios from "axios";\n\nconst response = await {call};\n\nconsole.log(response.data);'

    # Python (requests)
    args = [f'    "{url}",',
            "    headers={",
            "        \"Authorization\": f\"Bearer {os.environ['FAYE_API_TOKEN']}\",",
            "        \"Content-Type\": \"application/json\",",
            "    },"]
    if body is not None:
        args.append(f"    json={py_lit(body, 4)},")
    args.append("    timeout=30,")
    call = "requests.request(\n    \"" + method + "\",\n" if method not in ("GET", "POST", "DELETE") else f"requests.{method.lower()}(\n"
    out["Python"] = ("import os\n\nimport requests\n\n"
                     f"response = {call}" + "\n".join(args) + "\n)\n\ndata = response.json()")

    # Ruby (net/http)
    klass = {"GET": "Get", "POST": "Post", "DELETE": "Delete"}[method]
    rb = ['require "json"', 'require "net/http"', "", f'uri = URI("{url}")',
          f"request = Net::HTTP::{klass}.new(uri)",
          'request["Authorization"] = "Bearer #{ENV.fetch("FAYE_API_TOKEN")}"',
          'request["Content-Type"] = "application/json"']
    if body is not None:
        rb.append(f"request.body = JSON.generate({rb_lit(body)})")
    rb += ["", "response = Net::HTTP.start(uri.hostname, uri.port, use_ssl: true) do |http|",
           "  http.request(request)", "end", "", "data = JSON.parse(response.body)"]
    out["Ruby"] = "\n".join(rb)

    # PHP (Guzzle)
    php_opts = ["    'headers' => [",
                "        'Authorization' => 'Bearer ' . getenv('FAYE_API_TOKEN'),",
                "        'Content-Type' => 'application/json',",
                "    ],"]
    if body is not None:
        php_opts.append(f"    'json' => {php_lit(body, 4)},")
    php_opts.append("    'http_errors' => false,")
    out["PHP"] = ("<?php\n\nrequire 'vendor/autoload.php';\n\n"
                  "$client = new GuzzleHttp\\Client();\n\n"
                  f"$response = $client->request('{method}', '{url}', [\n" + "\n".join(php_opts) + "\n]);\n\n"
                  "$data = json_decode((string) $response->getBody(), true);")

    # Java (java.net.http, Java 15+)
    java = ["import java.net.URI;", "import java.net.http.HttpClient;", "import java.net.http.HttpRequest;",
            "import java.net.http.HttpResponse;", ""]
    if body is not None:
        java += ['String body = """', indent(json.dumps(body, indent=2), 4), '    """;', ""]
        publisher = "HttpRequest.BodyPublishers.ofString(body)"
        verb = f".POST({publisher})" if method == "POST" else f'.method("{method}", {publisher})'
    else:
        verb = ".GET()" if method == "GET" else f'.method("{method}", HttpRequest.BodyPublishers.noBody())'
    java += ["HttpRequest request = HttpRequest.newBuilder()",
             f'    .uri(URI.create("{url}"))',
             '    .header("Authorization", "Bearer " + System.getenv("FAYE_API_TOKEN"))',
             '    .header("Content-Type", "application/json")']
    java += [f"    {verb}", "    .build();", "",
             "HttpResponse<String> response = HttpClient.newHttpClient()",
             "    .send(request, HttpResponse.BodyHandlers.ofString());"]
    out["Java"] = "\n".join(java)

    # Go (net/http)
    imports = ['"fmt"', '"io"', '"net/http"', '"os"'] + (['"strings"'] if body is not None else [])
    go = ["package main", "", "import (", *[f"\t{i}" for i in imports], ")", "", "func main() {"]
    if body is not None:
        go += ["\tbody := strings.NewReader(`" + json.dumps(body, indent=2).replace("\n", "\n\t") + "`)", ""]
        go.append(f'\treq, _ := http.NewRequest("{method}", "{url}", body)')
    else:
        go.append(f'\treq, _ := http.NewRequest("{method}", "{url}", nil)')
    go.append('\treq.Header.Set("Authorization", "Bearer "+os.Getenv("FAYE_API_TOKEN"))')
    go.append('\treq.Header.Set("Content-Type", "application/json")')
    go += ["", "\tres, err := http.DefaultClient.Do(req)", "\tif err != nil {", "\t\tpanic(err)", "\t}",
           "\tdefer res.Body.Close()", "", "\tdata, _ := io.ReadAll(res.Body)",
           "\tfmt.Println(res.StatusCode, string(data))", "}"]
    out["Go"] = "\n".join(go)
    return out


# ---------------------------------------------------------------------------
# Shared data
# ---------------------------------------------------------------------------

TRAVELLER = {
    "dateOfBirth": "1985-05-15", "state": "CA", "country": "US",
    "email": "jane.doe@example.com", "mainTraveller": True, "firstName": "Jane", "lastName": "Doe",
    "streetAndNumber": "123 Main St", "city": "San Francisco", "zipCode": "94102",
    "isDriver": False,
}

QUOTE_BODY = {
    "departureDate": "2027-08-15",
    "returnDate": "2027-08-22",
    "destination": [{"country": "FR"}],
    "tripCost": 5200,
    "tripType": "roundTrip",
    "residence": "CA",
    "travellers": [TRAVELLER],
}

# Requote with updated traveller details. travellers replaces the quote's full list.
REQUOTE_BODY = {
    "quoteHash": "abc123def456",
    "tripCost": 6100,
    "travellers": [TRAVELLER],
}

QUOTES_201 = {
    "groupHash": "group123def456",
    "quotes": [{
        "product": "PR-STANDARD-01",
        "productName": "Faye Travel Protection",
        "quote": {
            "currentPrice": 375.35,
            "quoteHash": "abc123def456",
            "coverageOptions": {"trcOption": {"available": True, "selected": False, "price": 110.24}},
            "policyExampleUrl": "https://example.com/sample-policy.pdf",
            "quoteUrl": "https://example.com/quote.pdf",
            "quotePageUrl": "https://example.com/quote",
            "offerDescription": {
                "whatsCovered": {
                    "trip": {
                        "title": "Trip protection",
                        "items": [{"title": "Trip cancellation", "amountDescription": "Up to 100% of trip cost"}],
                    },
                },
                "disclaimer": "Disclaimer text to show with the offer.",
            },
        },
    }],
}

RECALC_BODY = {
    "quoteHash": "abc123def456",
    "tripCost": 7500,
    "coverageOptions": {
        "trcOption": {"selected": True},
        "cfarOption": {"selected": True, "initialDepositDate": "2026-12-15"},
    },
}

RECALC_201 = {
    "groupHash": "group123def456",
    "quotes": [{
        "product": "PR-STANDARD-01",
        "productName": "Faye Travel Protection",
        "quote": {
            "currentPrice": 512.8,
            "quoteHash": "abc123def456",
            "coverageOptions": {
                "trcOption": {"available": True, "selected": True, "price": 158.97},
                "cfarOption": {"available": True, "selected": True, "price": 98.6},
            },
            "policyExampleUrl": "https://example.com/sample-policy.pdf",
        },
    }],
}


PURCHASE_BODY = {
    "policyCodeHash": "abc123def456",
    "paymentInfo": {"paymentService": "checkOut", "paymentToken": "tok_checkout_single_use_token"},
}

# Purchase with the optional policy holder address, shown in a collapsed section of the Policies guide.
PURCHASE_ADDRESS_BODY = {
    **PURCHASE_BODY,
    "address": {
        "streetAndNumber": "123 Main St", "apartment": "Apt 4B", "city": "San Francisco",
        "zipCode": "94102", "areaLevel1": "CA", "country": "US",
    },
}

PURCHASE_201 = {
    "purchaseId": "P26-1234",
    "totalPrice": 375.35,
    "paymentIntent": "pi_3MtweELkdIwHu7ix0Dt0gF2H",
    "policyUrl": "https://example.com/policy.pdf",
    "receiptUrl": "https://example.com/receipt.pdf",
}


def err(status, message, error=None):
    # Same key order as the endpoint reference: message, error, statusCode.
    body = {"message": message}
    if error:
        body["error"] = error
    body["statusCode"] = status
    return body


E403 = ("403 Forbidden", err(403, "Forbidden resource", "Forbidden"))


def api(label, method, path, body, responses):
    return {"kind": "api", "label": label, "samples": request_samples(method, path, body), "responses": responses}


def custom(label, samples, responses=()):
    return {"kind": "custom", "label": label, "samples": samples, "responses": list(responses)}


# ---------------------------------------------------------------------------
# Hand-written samples
# ---------------------------------------------------------------------------

CHECKOUT_TOKEN = {"JavaScript": """// In the browser, with Flow loaded from https://checkout-web-components.checkout.com/index.js.
// Use the public key, base URL prefix, and payment session that Faye provides.
const checkout = await CheckoutWebComponents({
  publicKey: CHECKOUT_PUBLIC_KEY,
  baseURLPrefix: CHECKOUT_BASE_URL_PREFIX,
  paymentSession: CHECKOUT_PAYMENT_SESSION,
  environment: "sandbox", // "production" when you go live
});

// Mount the card component in your checkout form, such as <div id="card-container"></div>.
const cardComponent = checkout.create("card");
if (await cardComponent.isAvailable()) {
  cardComponent.mount("#card-container");
}

// tokenize() runs from your own pay button.
document.getElementById("pay-button").addEventListener("click", async () => {
  const { data } = await cardComponent.tokenize();

  // Send the token to your backend for the purchase request.
  await sendTokenToBackend(data.token);
});"""}

STRIPE_TOKEN = {"JavaScript": """// In the browser, with Stripe.js loaded from https://js.stripe.com/v3.
const stripe = Stripe(STRIPE_PUBLISHABLE_KEY);

// Mount the Card Element in your checkout form, such as <div id="card-element"></div>.
const elements = stripe.elements();
const cardElement = elements.create("card");
cardElement.mount("#card-element");

// When the traveller submits the form, create a single-use card token.
const { token, error } = await stripe.createToken(cardElement, {
  name: "Jane Doe",
  address_zip: "94105",
});

if (error) {
  // Show error.message next to the card field.
  throw new Error(error.message);
}

// Send the token (tok_...) to your backend for the purchase request.
const paymentToken = token.id;"""}

# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

PAGES = {
    "flights/add-ons.mdx": [
        api("Select add-ons", "POST", "/v2/quote/recalculate", RECALC_BODY, [
            ("201 Created", RECALC_201),
            ("400 Rule", err(400, "Initial deposit date is required for CFAR coverage.", "Bad Request")),
            E403,
        ]),
    ],
}


# Pages whose samples sit in the body, between {/* code-samples:start */} and {/* code-samples:end */}.
INLINE = {
    "flights/authentication.mdx": api("Authenticated request", "GET", "/v2/quote/multi/group123def456", None, []),
}

# Pages with several samples in the body, each between {/* code-samples:start NAME */} and
# {/* code-samples:end NAME */}, next to the section it belongs to. Responses follow the request.
SECTIONS = {
    "flights/quotes.mdx": {
        "quote-request": api("Get quote", "POST", "/v2/quote/multi", QUOTE_BODY, []),
        "quote-response": custom("Get quote response", {}, [("201 Created", QUOTES_201)]),
        "requote-request": api("Requote", "POST", "/v2/quote/recalculate", REQUOTE_BODY, []),
    },
    "flights/policies.mdx": {
        "purchase-request": api("Purchase policy", "POST", "/v2/purchase", PURCHASE_BODY, []),
        "purchase-address-request": api("Purchase policy with address", "POST", "/v2/purchase", PURCHASE_ADDRESS_BODY, []),
        "purchase-response": custom("Purchase policy response", {}, [("201 Created", PURCHASE_201)]),
    },
    "flights/card-tokenization.mdx": {
        "checkout-token": custom("Checkout.com token", CHECKOUT_TOKEN),
        "stripe-token": custom("Stripe token", STRIPE_TOKEN),
    },
}


def render_inline(item):
    parts = ["{/* code-samples:start */}", "", "<CodeGroup>", ""]
    for lang in LANGS:
        if lang in item["samples"]:
            parts += [f"```{FENCE[lang]} {lang}", item["samples"][lang], "```", ""]
    parts += ["</CodeGroup>", "", "{/* code-samples:end */}"]
    return "\n".join(parts)


def render_section(item, name):
    parts = [f"{{/* code-samples:start {name} */}}", ""]
    if item["samples"]:
        parts += ["<CodeGroup>", ""]
        for lang in LANGS:
            if lang in item["samples"]:
                parts += [f"```{FENCE[lang]} {lang}", item["samples"][lang], "```", ""]
        parts += ["</CodeGroup>", ""]
    if item["responses"]:
        parts += ["<CodeGroup>", ""]
        for title, body in item["responses"]:
            parts += [f"```json {title}", json.dumps(body, indent=2), "```", ""]
        parts += ["</CodeGroup>", ""]
    parts.append(f"{{/* code-samples:end {name} */}}")
    return "\n".join(parts)

def render(items):
    parts = ["<Panel>", ""]
    for item in items:
        parts += [f'<p className="fy-code-label">{item["label"]}</p>', "", "<CodeGroup>", ""]
        for lang in LANGS:
            if lang in item["samples"]:
                parts += [f"```{FENCE[lang]} {lang}", item["samples"][lang], "```", ""]
        parts += ["</CodeGroup>", ""]
        if item["responses"]:
            parts += ["<CodeGroup>", ""]
            for title, body in item["responses"]:
                parts += [f"```json {title}", json.dumps(body, indent=2), "```", ""]
            parts += ["</CodeGroup>", ""]
    parts.append("</Panel>")
    return "\n".join(parts) + "\n"


def main():
    for page, items in PAGES.items():
        path = ROOT / page
        text = path.read_text()
        starts = [i for i in (text.find("\n<Panel>"), text.find("\n<RequestExample>")) if i != -1]
        if not starts:
            raise SystemExit(f"{page}: no <Panel> or <RequestExample> to replace")
        path.write_text(text[: min(starts)].rstrip() + "\n\n" + render(items))
        print("wrote", page)
    for page, item in INLINE.items():
        path = ROOT / page
        text = path.read_text()
        start, end = "{/* code-samples:start */}", "{/* code-samples:end */}"
        if start not in text or end not in text:
            raise SystemExit(f"{page}: missing {start} ... {end} markers")
        a, b = text.index(start), text.index(end) + len(end)
        path.write_text(text[:a] + render_inline(item) + text[b:])
        print("wrote", page)
    for page, named in SECTIONS.items():
        path = ROOT / page
        text = path.read_text()
        for name, item in named.items():
            start, end = f"{{/* code-samples:start {name} */}}", f"{{/* code-samples:end {name} */}}"
            if start not in text or end not in text:
                raise SystemExit(f"{page}: missing {start} ... {end} markers")
            a, b = text.index(start), text.index(end) + len(end)
            text = text[:a] + render_section(item, name) + text[b:]
        path.write_text(text)
        print("wrote", page)


if __name__ == "__main__":
    main()
