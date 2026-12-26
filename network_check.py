"""Read the hostname of a Cisco IOS XE device over NETCONF."""
import os
import xml.etree.ElementTree as ET

from ncclient import manager

NS = "http://cisco.com/ns/yang/Cisco-IOS-XE-native"
FILTER = f'<native xmlns="{NS}"><hostname/></native>'


def parse_hostname(xml):
    return ET.fromstring(xml).findtext(f".//{{{NS}}}hostname")


def get_hostname():
    # hostkey_verify=False is acceptable for a class lab, not for production.
    with manager.connect(
            host=os.environ["NETCONF_HOST"],
            port=int(os.getenv("NETCONF_PORT", "830")),
            username=os.environ["NETCONF_USER"],
            password=os.environ["NETCONF_PASS"],
            hostkey_verify=False, look_for_keys=False, allow_agent=False,
            device_params={"name": "iosxe"}, timeout=20) as device:
        reply = device.get_config("running", filter=("subtree", FILTER))
        return parse_hostname(reply.data_xml)


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    print(get_hostname())
