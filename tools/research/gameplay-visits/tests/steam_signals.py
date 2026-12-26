"""In-fixture checks for the current phase only. Never copy a console line out."""
import re

EXIT = re.compile(r'^WITNESS_OUT t=[0-9]{1,6}\.[0-9]{4} drop=([01])$', re.MULTILINE)
REASON = re.compile(r"^(?:Reason: *|Dropped [^\r\n]+ from server(?: *\(|[: ]+))"
                    r"(Timed out|Client sent 'drop')\)?[. ]*$", re.MULTILINE | re.IGNORECASE)


def observed_drop(phase):
    """Pass only complete lines appended after the client command or the traffic cut."""
    observed = EXIT.findall(phase)
    if not observed:
        return False
    if observed != ['1']:
        raise ValueError('Unexpected map teardown or repeated departure during drop check')
    return True


def classify(phase):
    """Allowlist the reason in this private, one-client, disposable fixture."""
    if not observed_drop(phase):
        raise ValueError('Missing departure')
    reasons = REASON.findall(phase)
    if len(reasons) != 1 or len(re.findall(r'^Dropped .+$', phase, re.MULTILINE)) != 1:
        raise ValueError('Absent or ambiguous engine reason')
    sent = int(reasons[0].lower() == "client sent 'drop'")
    return f'ENGINE_REASON sent={sent} timeout={1 - sent}'
