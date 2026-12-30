"""python test_submit.py: the form's way to a checked addon, without the network."""
import io
import tempfile
import zipfile
from pathlib import Path

import submit
from teknoarcade.launcher import LaunchError

LINK = "[a.zip](https://github.com/user-attachments/files/123/a.zip)"
THEME = 'name: x\ntheme: {background: "#14051c", surface: "#3f1450", accent: "#db2777", accent_end: "#7c3aed"}\n'


def form(name="Candy Lights", link=LINK, boxes="- [x] a\n- [X] b"):
    return (f"### Name\n\n{name}\n\n### Kind\n\nLook And Sound\n\n### Version\n\n1.0\n\n### What Does It Do?\n\nPink @all `x`\n\n"
            f"### Your Addon's Zip File\n\n{link}\n\n### Before You Send It\n\n{boxes}\n")


def send(body, **files):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for name, text in files.items():
            z.writestr(name.replace("__", "."), text)
    submit.download = lambda url, to: to.write_bytes(data.getvalue())
    with tempfile.TemporaryDirectory() as tmp:
        try:
            a = submit.receive(body, "maker", Path(tmp))
        except LaunchError as e:
            return str(e)
        return a.id, a.data, submit.summary(a, "maker", 7, a)


aid, data, text = send(form(), addon__yaml=THEME)
assert aid == "candy-lights" and data["name"] == "Candy Lights" and data["author"] == "maker" and data["version"] == "1.0"
assert "`Pink @all x`" in text and "`#db2777`" in text and "This replaces" in text and "Closes #7" in text
assert "no zip file" in send(form(link="https://evil.test/a.zip"), addon__yaml=THEME)
assert "Tick both" in send(form(boxes="- [x] a\n- [ ] b"), addon__yaml=THEME)
assert "at least one letter" in send(form(name="../.."), addon__yaml=THEME)
assert "program" in send(form(), addon__yaml=THEME, run__exe="MZ")
assert "too light" in send(form(), addon__yaml=THEME.replace("#3f1450", "#ffffff"))
assert "no addon.yaml" in send(form(), readme__txt="hi")
assert "already comes with" in send(form(name="Neon Arcade"), addon__yaml=THEME)
print("good")
