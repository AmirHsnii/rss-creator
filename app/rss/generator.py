from datetime import datetime, timezone
from xml.dom import minidom
from xml.etree.ElementTree import Element, SubElement, register_namespace, tostring

ATOM_NS = "http://www.w3.org/2005/Atom"
SY_NS = "http://purl.org/rss/1.0/modules/syndication/"


def _pretty_xml(xml_text: str) -> str:
    doc = minidom.parseString(xml_text.encode("utf-8"))
    return doc.toprettyxml(indent="  ", encoding="UTF-8").decode("utf-8")


def build_rss_xml(config: dict, items: list[dict], self_feed_url: str) -> str:
    register_namespace("content", "http://purl.org/rss/1.0/modules/content/")
    register_namespace("wfw", "http://wellformedweb.org/CommentAPI/")
    register_namespace("dc", "http://purl.org/dc/elements/1.1/")
    register_namespace("atom", ATOM_NS)
    register_namespace("sy", SY_NS)
    register_namespace("slash", "http://purl.org/rss/1.0/modules/slash/")
    register_namespace("media", "http://search.yahoo.com/mrss/")
    register_namespace("snf", "http://www.smartnews.be/snf")

    rss = Element("rss", {"version": "2.0"})
    channel = SubElement(rss, "channel")
    SubElement(channel, "title").text = config.get("channel_title") or config.get("name") or "RSS Feed"
    SubElement(channel, "link").text = config["url"]
    SubElement(channel, "description").text = config.get("channel_description") or f"Archive feed for {config['url']}"
    SubElement(channel, "language").text = "en"
    SubElement(
        channel,
        f"{{{ATOM_NS}}}link",
        {"href": self_feed_url, "rel": "self", "type": "application/rss+xml"},
    )
    SubElement(channel, "copyright").text = config.get("name") or "RssRo"

    feed_date = next(
        (item.get("publish_time_rfc822") for item in items if item.get("publish_time_rfc822")),
        datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S %z"),
    )
    SubElement(channel, "lastBuildDate").text = feed_date
    SubElement(channel, f"{{{SY_NS}}}updatePeriod").text = "hourly"
    SubElement(channel, f"{{{SY_NS}}}updateFrequency").text = "1"

    for item in items:
        node = SubElement(channel, "item")
        SubElement(node, "title").text = item["title"]
        SubElement(node, "link").text = item["link"]
        SubElement(node, "description").text = item["description"]
        SubElement(
            node,
            "enclosure",
            url=item["image_url"],
            type="image/jpeg",
            length="0",
        )

    return _pretty_xml(tostring(rss, encoding="unicode"))
