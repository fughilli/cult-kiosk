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
        # Offering meter, refreshed in the background (see get_meter).
        self.meter = {"count": 0, "size": 13, "vortex_until": None}
        self.meter_period = 15
        self.meter_last = 0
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

    def expire_applicant(self, applicant: applicant.Applicant):
        """Nobody held the scanner before the countdown ran out."""
        try:
            response = requests.get(
                f"{self.base_url}/expire",
                params={'uuid': applicant.uuid},
                headers=self.headers, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error expiring applicant: {e}")
            return {'success': False}

    def get_meter(self) -> dict:
        """Latest offering meter; refreshes in the background every 15s."""
        with self.lock:
            stale = time.time() - self.meter_last >= self.meter_period
            if stale:
                self.meter_last = time.time()
            meter = dict(self.meter)
        if stale:
            threading.Thread(target=self._fetch_meter, daemon=True).start()
        return meter

    def refresh_meter_soon(self):
        with self.lock:
            self.meter_last = 0

    def _fetch_meter(self):
        try:
            response = requests.get(
                f"{self.base_url}/meter", headers=self.headers, timeout=10)
            response.raise_for_status()
            with self.lock:
                self.meter = response.json()
        except Exception as e:
            print(f"Error fetching meter: {e}")

    def get_latest_applicant(self) -> Optional[applicant.Applicant]:
        with self.lock:
            return self.applicant
