
from lxml import html as lxml_html
from lxml.etree import _Element


def extract_by_xpath(html_content, rules, base_url=None):
    """
    通用递归 XPath 提取器。

    Args:
        html_content: HTML 字符串
        rules: XPath 规则列表
        base_url: 可选，URL 补全基地址

    Returns:
        dict: 嵌套提取结果
    """

    from urllib.parse import urljoin

    tree = lxml_html.fromstring(html_content)

    def evaluate(context, xpath):
        try:
            return context.xpath(xpath)
        except Exception as e:
            raise ValueError(
                f"XPath 执行失败: {xpath}\n原因: {e}"
            ) from e

    def convert_value(value):
        if isinstance(value, _Element):
            return value.text_content().strip()

        if isinstance(value, bytes):
            return value.decode("utf-8", errors="replace").strip()

        if isinstance(value, str):
            return value.strip()

        return value

    def parse_rule(context, rule):
        name = rule["name"]
        xpath = rule["xpath"]
        sub_rules = rule.get("sub", [])

        matches = evaluate(context, xpath)

        # 有子规则：逐个遍历匹配的节点
        if sub_rules:
            results = []

            if not isinstance(matches, list):
                matches = [matches]

            for item in matches:
                if not isinstance(item, _Element):
                    continue

                record = {}

                for sub_rule in sub_rules:
                    sub_name, sub_value = parse_rule(item, sub_rule)
                    record[sub_name] = sub_value

                results.append(record)

            return name, results

        # XPath 标量结果，例如 string()、count()
        if not isinstance(matches, list):
            value = convert_value(matches)
            return name, value if value != "" else None

        # XPath 节点集结果
        values = [convert_value(item) for item in matches]

        if not values:
            return name, None

        if len(values) == 1:
            return name, values[0]

        return name, values

    result = {}

    for rule in rules:
        name, value = parse_rule(tree, rule)
        result[name] = value

    # 可选：补全所有 url 字段
    if base_url:
        def fix_urls(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if key.lower() in ("url", "href") and isinstance(value, str):
                        obj[key] = urljoin(base_url, value)
                    else:
                        fix_urls(value)

            elif isinstance(obj, list):
                for item in obj:
                    fix_urls(item)

        fix_urls(result)

    return result


# XPath 配置
cgpath = [
    {
        "name": "article",
        "xpath": '//*[@id="archive"]/article[@itemtype="http://schema.org/BlogPosting"]',
        "sub": [
            {
                "name": "title",
                "xpath": "normalize-space(string(.//h2[@itemprop='headline']))"
            },
            {
                "name": "url",
                "xpath": "./a/@href"
            }
        ]
    }
]

hjpath = [
    {
        "name": "article",
        "xpath": '//*[contains(concat(" ", normalize-space(@class), " "), " xqbj-list-rows ")]',
        "sub": [
            {
                "name": "title",
                "xpath": 'normalize-space(string(.//div[contains(@class,"xqbj-list-rows-image-title")]/h3))'
            },
            {
                "name": "url",
                "xpath": '(.//div[contains(@class,"xqbj-list-rows-image")]/a/@href)[1]'
            }
        ]
    }
]


# 测试
# with open("51cg1.txt", "r", encoding="utf-8") as fd:
#     ahtml = fd.read()
# ret = extract_by_xpath(
#     ahtml,
#     cgpath
# )



# 测试
with open("hjwang.txt", "r", encoding="utf-8") as fd:
    ahtml = fd.read()

ret = extract_by_xpath(
    ahtml,
    hjpath
)

print(ret)
