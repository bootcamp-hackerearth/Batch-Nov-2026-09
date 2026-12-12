from loyalty.domain.earn import earn_points

from loyalty.exceptions import InvalidAmountError

from loyalty.utils.file_handler import (
    save_json,
    load_json
)

from loyalty.utils.api_client import fetch_json


print("===== CUSTOM EXCEPTIONS =====")

try:

    earn_points(100, 200)

except InvalidAmountError as error:

    print("Custom Exception:", error)

finally:

    print("Transaction validation completed")


print("\n===== FILE HANDLING =====")

sample_data = {
    "member_id": "DEMO001",
    "tier": "Silver",
    "points": 500
}

file_path = "data/demo_member.json"

save_json(file_path, sample_data)

print("Data saved successfully")

loaded_data = load_json(file_path)

print("Loaded Data:", loaded_data)


print("\n===== REQUESTS LIBRARY =====")

try:

    data = fetch_json(
        "https://jsonplaceholder.typicode.com/users/1"
    )

    print("API Status: Success")
    print("User ID:", data.get("id"))
    print("Name:", data.get("name"))

except (ConnectionError, ValueError) as error:

    print("API Error:", error)


print("\nDemonstration completed")