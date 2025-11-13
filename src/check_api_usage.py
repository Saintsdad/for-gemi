import datetime
import os.path
import time

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Note: We are including the original calendar scope so the token works for both scripts.
SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/monitoring.read"
]

# The project ID which is used in the monitoring query
PROJECT_ID = "gemini-assistant-3579"


def main():
    """Shows basic usage of the Cloud Monitoring API.
    Prints the number of Google Calendar API requests in the last 24 hours.
    """
    creds = None
    # The file token.json stores the user's access and refresh tokens.
    if os.path.exists("credentials/token.json"):
        creds = Credentials.from_authorized_user_file("credentials/token.json", SCOPES)
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            # Before refreshing, check if the scopes have changed.
            if set(creds.scopes) != set(SCOPES):
                # Scopes have changed, need to re-authenticate.
                flow = InstalledAppFlow.from_client_secrets_file(
                    "credentials/client_secret.json", SCOPES
                )
                creds = flow.run_local_server(port=0)
            else:
                creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials/client_secret.json", SCOPES
            )
            creds = flow.run_local_server(port=0)
        # Save the credentials for the next run
        with open("credentials/token.json", "w") as token:
            token.write(creds.to_json())

    try:
        service = build("monitoring", "v3", credentials=creds)

        # Define the time interval for the last 24 hours
        now = time.time()
        seconds = int(now)
        nanos = int((now - seconds) * 10**9)
        interval = {
            "endTime": {"seconds": seconds, "nanos": nanos},
            "startTime": {"seconds": seconds - 86400, "nanos": nanos},
        }

        # The MQL query to get the request count for the Calendar API
        mql_query = (
            f"fetch consumed_api"
            f" | metric 'serviceruntime.googleapis.com/api/request_count'"
            f" | filter resource.project_id == '{PROJECT_ID}'"
            f"    && resource.service == 'calendar-json.googleapis.com'"
            f" | group_by [], [value_request_count: sum(value.request_count)]"
        )

        request = (
            service.projects()
            .timeSeries()
            .query(
                name=f"projects/{PROJECT_ID}",
                body={"query": mql_query},
            )
        )
        
        print("Checking API usage for the last 24 hours...")
        response = request.execute()

        if 'timeSeriesData' in response and response['timeSeriesData']:
            # The result of a group_by without grouping fields is a single time series.
            points = response['timeSeriesData'][0].get('pointData', [])
            if points:
                # Get the most recent point
                request_count = points[0]['values'][0]['int64Value']
                print(f"Total Google Calendar API requests in the last 24 hours: {request_count}")
            else:
                print("No Google Calendar API requests recorded in the last 24 hours.")
        else:
            print("No Google Calendar API requests recorded in the last 24 hours.")


    except HttpError as error:
        print(f"An error occurred: {error}")


if __name__ == "__main__":
    main()
