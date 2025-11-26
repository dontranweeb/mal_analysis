import secrets
import string
import urllib.parse
import webbrowser
import requests
import requests
import pandas as pd

# === CONFIG ===
CLIENT_ID = "CLIENT_ID IN MAL API SETTINGS"
CLIENT_SECRET = "CLIENT_SECRET IN MAL API SETTINGS"  # "" if you don't have one
REDIRECT_URI = "http://localhost/callback"  # Must match your MAL app settings

AUTH_URL = "https://myanimelist.net/v1/oauth2/authorize"
TOKEN_URL = "https://myanimelist.net/v1/oauth2/token"


# === PKCE HELPERS ===
def generate_code_verifier(length: int = 64) -> str:
    """
    Generate a high-entropy code_verifier.
    MAL requires 43–128 chars, plain method.
    """
    chars = string.ascii_letters + string.digits + "-._~"
    return "".join(secrets.choice(chars) for _ in range(length))


# For MAL: code_challenge_method = "plain", so code_challenge == code_verifier
code_verifier = generate_code_verifier()
code_challenge = code_verifier

# CSRF protection
state = secrets.token_urlsafe(16)

# === STEP 2: Build authorization URL ===
params = {
    "response_type": "code",
    "client_id": CLIENT_ID,
    "state": state,
    "redirect_uri": REDIRECT_URI,
    "code_challenge": code_challenge,
    "code_challenge_method": "plain",
    # You can add scope here if MAL supports it for your app, e.g.:
    # "scope": "profile",
}

auth_request_url = AUTH_URL + "?" + urllib.parse.urlencode(params)

print("Open this URL in your browser and authorize the app:\n")
print(auth_request_url)
print()

# Optionally auto-open browser:
try:
    webbrowser.open(auth_request_url)
except Exception:
    pass

# === STEP 5: Get redirect URL (manual for now) ===
redirect_response = input("Paste the full redirect URL from the browser: ").strip()

parsed = urllib.parse.urlparse(redirect_response)
query = urllib.parse.parse_qs(parsed.query)

if "error" in query:
    print("Authorization error:", query["error"])
    raise SystemExit

code_list = query.get("code")
state_returned_list = query.get("state")

if not code_list:
    raise SystemExit("No 'code' parameter found in callback URL.")

auth_code = code_list[0]
state_returned = state_returned_list[0] if state_returned_list else None

if state_returned != state:
    raise SystemExit("State mismatch! Possible CSRF or wrong redirect URL.")

print("\nAuthorization code received.")
print("Exchanging code for tokens...")

# === STEP 6: Exchange code + code_verifier for tokens ===
# Scheme 2: credentials in request body (from MAL docs)
data = {
    "client_id": CLIENT_ID,
    "client_secret": CLIENT_SECRET,  # omit if you truly don’t have one
    "grant_type": "authorization_code",
    "code": auth_code,
    "redirect_uri": REDIRECT_URI,
    "code_verifier": code_verifier,
}

token_resp = requests.post(TOKEN_URL, data=data)

if not token_resp.ok:
    print("Token request failed:", token_resp.status_code, token_resp.text)
    raise SystemExit

tokens = token_resp.json()
print("\nTokens:")
print(tokens)

access_token = tokens["access_token"]

# === Use the access token (example: get your profile) ===
headers = {
    "Authorization": f"Bearer {access_token}",
}

me_resp = requests.get(
    "https://api.myanimelist.net/v2/users/@me",
    headers=headers,
)

print("\nProfile endpoint status:", me_resp.status_code)
print("Response body:", me_resp.text)



pd.set_option("display.max_rows", None)        # show all rows
pd.set_option("display.max_columns", None)     # show all columns
pd.set_option("display.max_colwidth", None)    # don't truncate text
pd.set_option("display.width", 2000)           # wide display
access_token = tokens["access_token"]
USERNAMES = [
    "dfas",               # your own list
    "adsf",
    "adsf",
    "dfas",
    "adfs",
    "adfs",
    "adfs",
    "dafs",
    "dasf"
]



params = {
    "limit": 1000,   # max MAL allows per page is 1000
    "fields": "id,title,list_status"
}

headers = {
    "Authorization": f"Bearer {ACCESS_TOKEN}"
}

all_rows = []  # we'll collect data for ALL users here

for i in USERNAMES:
    print(f"\nFetching animelist for: {i}")
    url = f"https://api.myanimelist.net/v2/users/{i}/animelist"
    next_url = url
    local_params = params.copy()

    while next_url:
        response = requests.get(next_url, params=local_params, headers=headers)
        data = response.json()

        # safety debug
        if "data" not in data:
            print(f"[!] No 'data' key for {i}: {data}")
            break
        for item in data["data"]:
            #print(item)
            node = item["node"]                     # anime info
            list_status = item.get("list_status", {})  # user-specific info
            #print(list_status["status"])
            #print(node.get("id"))
            all_rows.append({
                "user": i,
                "id": node.get("id"),
                "title": node.get("title"),
                "my_list_status": list_status["status"],
            })

        # handle pagination
        paging = data.get("paging", {})
        next_url = paging.get("next")
        # after first request, the 'next' URL already has query params
        local_params = {}


# === Build one big DataFrame for everyone ===
df = pd.DataFrame(all_rows)
#print("\nRaw combined df.head():")
##print(df.head())

# === Filter completed only ===
#filtered = df[df["my_list_status"].isin(["completed", "watching"])]

#completed_df = df[df["my_list_status"] == "completed"]
completed_df = df[df["my_list_status"].isin(["completed","watching"])]
print(completed_df.head())
print("\nCompleted only (sample):")
#print(completed_df[["user", "title", "my_list_completed"]].head())


# === Count how many users completed each anime ===
common_df = (
    completed_df
    .groupby(["id", "title"], as_index=False)
    .agg(user_count=("user", "nunique"))
    .sort_values("user_count", ascending=False)
)

print("\nMost common completed anime across users:")
popular = common_df[common_df["user_count"] > 2]   # top 20

print(popular)
# If you only care about titles + count:
#print("\nTitles + count:")
#print(common_df[["title", "user_count"]].head(20))