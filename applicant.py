import dataclasses
import json


@dataclasses.dataclass
class Applicant:
    name: str
    uuid: str


class Encoder(json.JSONEncoder):
    def default(self, obj):
        if dataclasses.is_dataclass(obj):
            return dataclasses.asdict(obj)
        # Add more custom serialization rules here if necessary
        return super().default(obj)
