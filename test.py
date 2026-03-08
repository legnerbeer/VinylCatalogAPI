import requests

BASE_URL = "http://127.0.0.1:8000"

# 1. Sending a Registration Request
user_data = {
    "username": "Schatzi",
    "password": "1234",
    "email": "jasmindankwardt@gmail.com"
}

# response = requests.post(f"{BASE_URL}/register", json=user_data)
# print(f"Register Status: {response.status_code}")
# print(f"Response: {response.json()}")

# # 2. Sending a Login Request to get the JWT
# login_data = {
#     "username": "new_coder",
#     "password": "secret_password_123"
# }
#
# login_res = requests.post(f"{BASE_URL}/login", json=login_data)
# token = login_res.json().get("token")
# print(f"Your JWT Token: {token}")

verify_data = {
    "username": "Schatzi",
    "code": "204850"
}
response = requests.post(f"{BASE_URL}/verify", json=verify_data)
print(response.json())