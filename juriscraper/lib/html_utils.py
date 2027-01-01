#!/usr/bin/env python
import re
from copy import deepcopy
from logging import getLogger
from typing import cast
from urllib.parse import urlsplit, urlunsplit

import nh3
from httpx import Response
from lxml import etree, html
from lxml.etree import Element
from lxml.html import HtmlElement, fromstring, tostring

from juriscraper.lib.string_utils import clean_string

logger = getLogger()

try:
    # Use charset-normalizer for performance to detect the character encoding.
    import charset_normalizer as chardet
except ImportError:
    import chardet

ALLOWED_ATTRIBUTES: dict[str, set[str]] = deepcopy(nh3.ALLOWED_ATTRIBUTES)
ALLOWED_ATTRIBUTES["a"].update({"id", "onclick"})
ALLOWED_ATTRIBUTES["div"] = {"class", "id"}
ALLOWED_ATTRIBUTES["font"] = {"face", "size"}
ALLOWED_ATTRIBUTES["form"] = {"name", "method", "action"}
ALLOWED_ATTRIBUTES["input"] = {
    "class",
    "id",
    "name",
    "value",
    "type",
    "onclick",
}
ALLOWED_ATTRIBUTES["span"] = {"class"}
ALLOWED_ATTRIBUTES["table"].update({"border", "class"})
ALLOWED_ATTRIBUTES["tr"].add("class")

ALLOWED_TAGS: set[str] = deepcopy(nh3.ALLOWED_TAGS)
ALLOWED_TAGS.add("font")
ALLOWED_TAGS.add("form")
ALLOWED_TAGS.add("input")
ALLOWED_TAGS.add("script")


def get_xml_parsed_text(text: str) -> Element:
    return etree.fromstring(text)


def get_html_parsed_text(text: str) -> HtmlElement:
    return html.fromstring(text)


def get_html_from_element(element: HtmlElement) -> str:
    return tostring(element, encoding="unicode")


def get_html5_parsed_text(text: str) -> HtmlElement:
    """Return content using the html5parser, ideal for faulty html.

    This first uses nh3 to sanitize the html before parsing it with
    the usual lxml parser.

    :param text: The html of the document
    :return: an lxml.HtmlElement object
    """
    return fromstring(
        nh3.clean(
            text,
            strip_comments=False,
            attributes=ALLOWED_ATTRIBUTES,
            clean_content_tags=set(),
            tags=ALLOWED_TAGS,
        )
    )


def get_table_column_text(
    html: HtmlElement,
    cell_num: int,
    path_base: str | None = None,
    table_id: str = "",
) -> list[str]:
    table = f"table[@id='{table_id}']" if table_id else "table"
    path_cell = "//%s//tr/td[%d]" % (table, cell_num)
    path = path_base + path_cell if path_base is not None else path_cell
    cells = cast(list[HtmlElement], html.xpath(path))
    return [cell.text_content().strip() for cell in cells]


def get_table_column_links(
    html: HtmlElement,
    cell_num: int,
    path_base: str | None = None,
    table_id: str = "",
) -> list[str]:
    table = f"table[@id='{table_id}']" if table_id else "table"
    path_cell = "//%s//tr/td[%d]//a/@href" % (table, cell_num)
    path = path_base + path_cell if path_base else path_cell
    return cast(list[str], html.xpath(path))


def get_row_column_text(row: HtmlElement, cell_num: int) -> str:
    """Return string cell value for specified column.

    :param row: HtmlElement
    :param cell_num: int
    :return: string
    """
    cells = cast(list[HtmlElement], row.xpath(".//td[%d]" % cell_num))
    return cells[0].text_content().strip()


def get_row_column_links(row: HtmlElement, cell_num: int) -> str:
    """Return string href value for link in specified column.

    NOTE: if there are multiple links in the column, you might
    need to write your own function.

    :param row: HtmlElement
    :param cell_num: int
    :return: string
    """
    return cast(list[str], row.xpath(".//td[%d]//a/@href" % cell_num))[0]


def strip_bad_html_tags_insecure(
    text: str, remove_scripts: bool = True
) -> HtmlElement:
    """Remove bad HTML that isn't used by our parsers.

    This is insecure in the sense that it does not strip all JavaScript. lxml
    provides a `javascript` parameter that can be passed to the Cleaner object,
    but it will clean JS attributes off nodes, which we can't do because we
    parse those for useful data.

    :param text: The HTML str you wish to cleanup
    :param remove_scripts: Do we want to remove scripts
    :return: the cleaned HTML tree
    """

    assert isinstance(text, str), (
        f"`text` must be of type str, but is of type {type(text)}."
    )

    clean_content_tags = {"style"}
    if remove_scripts:
        clean_content_tags.add("script")
        tags = deepcopy(ALLOWED_TAGS)
        tags.remove("script")
    else:
        tags = ALLOWED_TAGS

    return fromstring(
        nh3.clean(
            text,
            strip_comments=False,
            attributes=ALLOWED_ATTRIBUTES,
            clean_content_tags=clean_content_tags,
            tags=tags,
        )
    )


def get_visible_text(html_content: str) -> str:
    html_tree = html.fromstring(html_content)
    text = cast(
        list[str],
        html_tree.xpath(
            """//text()[normalize-space() and not(parent::style |
                                                                 parent::link |
                                                                 parent::head |
                                                                 parent::script)]"""
        ),
    )
    return " ".join(text)


def set_response_encoding(request: Response) -> None:
    """Set the encoding if it isn't set already.

    Use charset-normalizer for added performance.
    """
    if request:
        # If the encoding is iso-8859-1, switch it to cp1252 (a superset)
        if request.encoding == "ISO-8859-1":
            request.encoding = "cp1252"

        if request.encoding is None:
            # Requests detects the encoding when the item is GET'ed using
            # HTTP headers, and then when r.text is accessed, if the
            # encoding hasn't been set by that point. By setting the
            # encoding here, we ensure that it's done by charset-normalizer,
            # if it hasn't been done with HTTP headers. This way it is done
            # before r.text is accessed (which would do it with vanilla
            # chardet). This is a big performance boon, and can be removed
            # once requests is upgraded
            if isinstance(request.content, str):
                as_bytes = request.content.encode()
                encoding = chardet.detect(as_bytes)["encoding"]
            else:
                encoding = chardet.detect(request.content)["encoding"]

            if encoding is not None:
                request.encoding = encoding
            else:
                logger.warning("Unable to determine response encoding.")


def clean_html(text: str) -> str:
    """Cleans up text before we make it into an HTML tree:
    1. Nukes <![CDATA stuff.
    2. Nukes XML encoding declarations
    3. Replaces </br> with <br/>
    4. Nukes invalid bytes in input
    5. ?
    """
    # Remove <![CDATA because it causes breakage in lxml.
    text = re.sub(r"<!\[CDATA\[", "", text)
    text = re.sub(r"\]\]>", "", text)

    # Remove <?xml> declaration in Unicode objects, because it causes an
    # error: "ValueError: Unicode strings with encoding declaration are not
    # supported."
    # Note that the error only occurs if the <?xml> tag has an "encoding"
    # attribute, but we remove it in all cases, as there's no downside to
    # removing it. This moves our encoding detection to chardet, rather than
    # lxml.
    if isinstance(text, str):
        text = re.sub(r"^\s*<\?xml\s+.*?\?>", "", text)

        # Remove HTML entities for invalid XML characters
        # Invalid chars: 0x00-0x08, 0x0B-0x0C, 0x0E-0x1F
        # Valid chars that look invalid: 0x09 (tab), 0x0A (LF), 0x0D (CR)
        # Decimal: &#0; through &#8;, &#11;, &#12;, &#14; through &#31;
        # Hex: &#x0; through &#x1F; (excluding 9, A, D)
        text = re.sub(
            r"&#([0-8]|11|12|1[4-9]|2[0-9]|3[01]);|"
            r"&#[xX]([0-8bceBCE]|1[0-9a-fA-F]);",
            "",
            text,
        )

    # Fix invalid bytes in XML (http://stackoverflow.com/questions/8733233/)
    return re.sub(
        "[^\u0020-\ud7ff\u0009\u000a\u000d\ue000-\ufffd"
        "\U00010000-\U0010ffff]+",
        "",
        text,
    )


def fix_links_but_keep_anchors(link: str) -> str:
    # Wrap the function below so that we have one that can be passed to
    # lxml's rewrite_links method, which doesn't accept any parameters.
    return fix_links_in_lxml_tree(link, keep_anchors=True)


def fix_links_in_lxml_tree(link: str, keep_anchors: bool = False) -> str:
    """Fix links in a lxml tree.

    :param link: the link to rewrite
    :param keep_anchors: Whether to nuke anchors at the ends of links.

    This function is called by the rewrite_links method of an lxml tree, and is
    used to normalize links in a few ways. It makes links absolute, works
    around buggy URLs and nukes anchors.

    Example: html_tree.rewrite_links(fix_links_in_lxml_tree, base_href=my_url)

    Some URLS, like the following, make no sense:
     - https://www.appeals2.az.gov/../Decisions/CR20130096OPN.pdf.
                                  ^^^^ -- This makes no sense!
    The fix is to remove any extra '/..' patterns at the beginning of the
    path.

    Others have annoying anchors on the end, like:
     - http://example.com/path/#anchor

    Note that lxml has a method generally for this purpose called
    make_links_absolute, but we cannot use it because it does not work
    around invalid relative URLS, nor remove anchors. This is a limitation
    of Python's urljoin that will be fixed in Python 3.5 according to a bug
    we filed: http://bugs.python.org/issue22118
    """
    url_parts = urlsplit(link)
    url = urlunsplit(
        url_parts[:2]
        + (re.sub(r"^(/\.\.)+", "", url_parts.path),)
        + url_parts[3:]
    )
    if keep_anchors:
        return url
    return url.split("#")[0]


def is_html(response: Response) -> bool:
    """Determines whether the item downloaded is an HTML document or something
    else."""
    return "text/html" in response.headers.get("content-type", "")


def table_to_array2d(table: HtmlElement) -> list[list[HtmlElement]]:
    """
    Extracts <td> elements from a table into a 2D array with the same layout as
    they have in the markup.

    :param table: The <table> element to parse.
    :return: A 2D array of <td> elements with the same layout as the table.
    """

    # Use direct children only to avoid picking up nested tables.
    rows = table.findall("./tr") or table.findall("./tbody/tr")

    return [list(row.findall("./td")) for row in rows]


def parse_table(table: HtmlElement) -> dict[str, list[HtmlElement]]:
    """
    Parse a table element into a dataframe

    :param table: The table element to parse.

    :returns: A dictionary mapping column headers to lists of cell elements.
    """
    # TODO: Would probably save a lot of time in future state scrapers to
    #  update this to handle tabular data that isn't stored in a table element,
    #  but that is a relatively large project and I'm not sure how often it
    #  would be useful.
    headers = [
        clean_string(th.text_content())
        for th in cast(list[HtmlElement], table.xpath(".//thead//th"))
    ]
    if len(headers) == 0:
        if (tr := table.find(".//tr")) is None:
            raise TypeError("Unable to find <tr> element.")
        headers = [str(i) for i in range(len(tr.findall(".//td")))]
        rows = table.findall("./tr")
    else:
        rows = table.findall("./tbody/tr")
    columns = {header: [] for header in headers}

    for row in rows:
        cells = cast(list[HtmlElement], row.xpath("./td"))
        for header, cell in zip(headers, cells):
            columns[header].append(cell)

    return columns


def get_all_text(element: HtmlElement) -> str:
    """
    Get all text from an element and its children.

    :param element: The parent element to get text from.

    :returns: Text content of the element and its children.
    """
    return "".join(cast(list[str], element.xpath(".//text()")))
