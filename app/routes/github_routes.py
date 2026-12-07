
from datetime import datetime, timedelta, timezone

import os
import requests

from flask import Blueprint, jsonify


github_bp = Blueprint(
    "github",
    __name__,
    url_prefix="/github"
)


@github_bp.route("/contributions", methods=["GET"])
def get_contributions():

    github_token = os.getenv("GITHUB_TOKEN")

    if not github_token:
        return jsonify({
            "success": False,
            "message": "GitHub API token is not configured."
        }), 503

    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=365)

    # GitHub GraphQL query
    query = """
    query($username: String!, $from: DateTime!, $to: DateTime!) {
        user(login: $username) {
            contributionsCollection(from: $from, to: $to) {
                restrictedContributionsCount
                hasAnyRestrictedContributions
                contributionCalendar {
                    totalContributions
                    weeks {
                        contributionDays {
                            date
                            contributionCount
                            color
                            weekday
                        }
                    }
                }
            }
        }
    }
    """

    variables = {
        "username": "reekyce",
        "from": start_date.isoformat(),
        "to": end_date.isoformat()
    }

    headers = {
        "Authorization": f"Bearer {github_token}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.post(
            "https://api.github.com/graphql",
            json={
                "query": query,
                "variables": variables
            },
            headers=headers,
            timeout=20
        )

        response.raise_for_status()
        result = response.json()

        if result.get("errors"):
            return jsonify({
                "success": False,
                "message": "GitHub GraphQL error.",
                "details": result["errors"]
            }), 502

        user_data = result.get("data", {}).get("user")

        if not user_data:
            return jsonify({
                "success": False,
                "message": "GitHub user was not found."
            }), 404

        collection = user_data["contributionsCollection"]
        calendar = collection["contributionCalendar"]

        return jsonify({
            "success": True,
            "username": "reekyce",
            "totalContributions": calendar["totalContributions"],
            "restrictedContributionsCount":
                collection["restrictedContributionsCount"],
            "hasAnyRestrictedContributions":
                collection["hasAnyRestrictedContributions"],
            "weeks": calendar["weeks"]
        })

    except requests.RequestException as error:
        return jsonify({
            "success": False,
            "message": "Unable to connect to GitHub.",
            "details": str(error)
        }), 502
