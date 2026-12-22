"""Conservative surface risks, never semantic verdicts."""

import re

AUX = re.compile(
    r"(?<!\w)(?:(?:m|te|s|ne|v|l|le|i|mi|ți|și|ni|vi|li)[-‐‑](?:am|ai|a|ați|au)|am|ai|ați|au)(?:\s+(?:mai|tot|și|deja))?\s+$",
    re.I,
)
SUPINE = re.compile(
    r"(?<!\w)(?:de|la|pentru|după|din|pe|spre|până la)\s+(?:mai\s+)?$", re.I
)


def risks(prefix, morph, participle):
    return (
        "VerbForm=Part" in morph or bool(participle and AUX.search(prefix)),
        bool(participle and SUPINE.search(prefix)),
    )
