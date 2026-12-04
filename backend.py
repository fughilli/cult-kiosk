import os
import requests
import threading
import json
import time
from typing import Optional

import applicant


class Backend:
    def __init__(self, address: str, port: int):
        self.address = address
        self.port = port
        self.last_invoked = 0
        self.period = 10  # Rate limit period in seconds
        self.applicant = None
        self.lock = threading.Lock()
        scheme = "https" if port == 443 else "http"
        self.base_url = f"{scheme}://{address}:{port}"
        # Shared secret for the Cloudflare backend's kiosk endpoints.
        self.headers = {}
        token = os.environ.get("KIOSK_TOKEN")
        if token:
            self.headers["X-Kiosk-Token"] = token

    def get_applicant(self) -> Optional[applicant.Applicant]:
        with self.lock:
            if self.applicant:
                applicant = self.applicant
                self.applicant = None
                return applicant

            current_time = time.time()
            if current_time - self.last_invoked < self.period:
                return None
            self.last_invoked = current_time

        thread = threading.Thread(target=self._fetch_applicant)
        thread.start()
        return None  # Returns immediately, request is processed in the background

    def _fetch_applicant(self):
        try:
            response = requests.get(
                f"{self.base_url}/passed", headers=self.headers, timeout=10)
            response.raise_for_status()

            applicants = response.json()
            print(f"Applicants received: {applicants}")
            if applicants:
                first_applicant_uuid = next(iter(applicants))
                with self.lock:
                    self.applicant = applicant.Applicant(
                        **applicants[first_applicant_uuid])
                    print(f"Stored applicant: {self.applicant}")
        except Exception as e:
            print(f"Error fetching applicants: {e}")

    def approve_applicant(self, applicant: applicant.Applicant):
        try:
            response = requests.get(
                f"{self.base_url}/accept",
                params={'uuid': applicant.uuid},
                headers=self.headers, timeout=10)
            response.raise_for_status()
            return response.json()  # This will contain the success status
        except Exception as e:
            print(f"Error accepting applicant: {e}")
            return {'success': False}

    def get_latest_applicant(self) -> Optional[applicant.Applicant]:
        with self.lock:
            return self.applicant
