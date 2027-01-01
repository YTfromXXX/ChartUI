"""Code-drawn picture of nine marionette Muses hung on five strings like notes. Deterministic; plain SVG. Each marionette hangs from a small control bar, never from a body."""
import pathlib

NS = pathlib.Path(__file__).resolve().parents[1]
ORDER = [("calliope", 1), ("clio", 2), ("euterpe", 3), ("thalia", 4), ("melpomene", 5), ("terpsichore", 4), ("erato", 3), ("polyhymnia", 2), ("urania", 1)]
COLORS = ["#F48FB1", "#64B5F6", "#FFD54F", "#81C784", "#BA68C8", "#4DD0E1", "#FF8A65", "#AED581", "#7986CB"]


def render_svg():
    ys = [70 + i * 34 for i in range(5)]
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 300" role="img" aria-labelledby="t d">',
             '<title id="t">Nine marionette Muses on five strings</title><desc id="d">Five horizontal strings; nine small puppets hang from control bars like notes.</desc>',
             '<rect width="640" height="300" fill="#10243B"/>']
    for y in ys:
        parts.append('<line x1="20" y1="%d" x2="620" y2="%d" stroke="#E8E3C8" stroke-width="2"/>' % (y, y))
    for i, (mid, pos) in enumerate(ORDER):
        x = 55 + i * 66
        y = ys[pos - 1]
        c = COLORS[i]
        parts.append('<g class="muse" data-muse="%s"><line x1="%d" y1="20" x2="%d" y2="%d" stroke="#E8E3C8" stroke-width="1"/><rect x="%d" y="18" width="16" height="4" fill="#E8E3C8"/>'
                     '<circle cx="%d" cy="%d" r="9" fill="%s"/><path d="M %d %d q 6 -16 12 0 z" fill="%s" fill-opacity="0.8"/><circle cx="%d" cy="%d" r="3" fill="#FFFFFF" fill-opacity="0.7"/></g>' % (mid, x, x, y - 9, x - 8, x, y, c, x - 6, y + 22, c, x + 12, y - 6))
    parts.append("</svg>\n")
    return "".join(parts)


if __name__ == "__main__":
    (NS / "play/muse_staff.svg").write_text(render_svg(), encoding="utf-8")
    print("wrote play/muse_staff.svg")
