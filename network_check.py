"""Read the lab router's name and ports over NETCONF."""
import os
import xml.etree.ElementTree as ET

from ncclient import manager

NS = "urn:devnet-group3:lab"  # must match lab/yang/devnet-lab.yang
FILTER = f'<router xmlns="{NS}"/>'


def parse_router(xml):
    """Return (hostname, {port name: enabled}) from a <get-config> reply."""
    router = ET.fromstring(xml).find(f".//{{{NS}}}router")
    if router is None:
        raise ValueError("no lab router data in the reply")
    ports = {p.findtext(f"{{{NS}}}name"):
             p.findtext(f"{{{NS}}}enabled", "true") == "true"
             for p in router.findall(f"{{{NS}}}port")}
    return router.findtext(f"{{{NS}}}hostname"), ports


def summarize(hostname, ports):
    text = f"{hostname} reachable, {sum(ports.values())} of {len(ports)} ports enabled"
    off = [name for name, enabled in ports.items() if not enabled]
    return f"{text} (off: {', '.join(off)})" if off else text


def get_status():
    # hostkey_verify=False is acceptable for a local lab, not for production.
    with manager.connect(
            host=os.environ["NETCONF_HOST"],
            port=int(os.getenv("NETCONF_PORT", "830")),
            username=os.environ["NETCONF_USER"],
            password=os.environ["NETCONF_PASS"],
            hostkey_verify=False, look_for_keys=False, allow_agent=False,
            timeout=20) as device:
        reply = device.get_config("running", filter=("subtree", FILTER))
        return summarize(*parse_router(reply.data_xml))


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    print(get_status())