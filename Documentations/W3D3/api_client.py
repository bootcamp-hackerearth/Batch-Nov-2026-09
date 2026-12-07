"""Call a public JSON API with requests, print selected fields, and handle errors."""

import requests


def fetch_post(post_id: int = 1) -> None:
    """Fetch a post from JSONPlaceholder and print selected fields."""
    url = f"https://jsonplaceholder.typicode.com/posts/{post_id}"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
    except requests.Timeout:
        print(f"Error: Request to {url} timed out.")
        return
    except requests.HTTPError as exc:
        print(f"HTTP error occurred: {exc} (status: {exc.response.status_code})")
        return
    except requests.RequestException as exc:
        print(f"Network error occurred: {exc}")
        return
    except ValueError as exc:
        print(f"Failed to parse JSON response: {exc}")
        return

    print(f"Post #{data.get('id')} (User {data.get('userId')})")
    print(f"Title: {data.get('title')}")
    print(f"Body:  {data.get('body')}")


if __name__ == "__main__":
    fetch_post(1)
