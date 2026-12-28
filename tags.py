import yaml

from common import BuildError, _DIR_DATA

with open(f"{_DIR_DATA}/tags.yml", "r") as f:
    tag_data = yaml.safe_load(f)

def style_tag(tag: str, faded: bool = False):
    def get_tag_color(tag):
        try:
            return tag_data[tag]['color']
        except KeyError:
            raise BuildError(f"error fetching color of tag: {tag}")

    if not tag in tag_data:
        raise BuildError(f"tag not found in config: {tag}")

    hashtag = '#' + str(tag) if not str(tag).startswith("#") else tag
    col = get_tag_color(tag) if not faded else "#B38B97"
    col_bg = col + "22"

    return f'<span class="tag" style="--col: {col}; --col-bg: {col_bg}"><a href="/t/{tag}/">{hashtag}</a></span>'

def generate_tags(tags):
    header = '<h2 class="pixel">all tags</h2>'
    tags = [style_tag(t) for t in sorted(tags)]
    return header + " ".join(tags)

