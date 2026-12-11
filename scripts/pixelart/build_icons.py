"""Turn devicon SVG logos into small pixel-art icons (data/icons.png).

    pip install cairosvg pillow
    npm pack devicon && tar xzf devicon-*.tgz      # gives package/icons/...
    python3 scripts/pixelart/build_icons.py path/to/package/icons

Only needed when the icon list changes: the result is committed.
Logos by devicon (MIT) and their respective owners.
"""
import io
import json
import os
import sys

import cairosvg
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
N = 18  # icon size in pixels, outline included

# name -> (devicon file, alpha threshold, dilation)
ICONS = {
    "java": ("java/java-original", 60, 0),
    "javascript": ("javascript/javascript-original", 110, 0),
    "typescript": ("typescript/typescript-original", 110, 0),
    "go": ("go/go-original", 90, 5),
    "react": ("react/react-original", 110, 0),
    "spring": ("spring/spring-original", 100, 0),
    "nodejs": ("nodejs/nodejs-plain", 100, 0),
    "express": ("express/express-original", 110, 0),
    "postgresql": ("postgresql/postgresql-original", 100, 0),
    "mysql": ("mysql/mysql-original", 60, 9),
    "mongodb": ("mongodb/mongodb-original", 60, 0),
    "firebase": ("firebase/firebase-original", 110, 0),
    "docker": ("docker/docker-original", 110, 0),
    "kubernetes": ("kubernetes/kubernetes-original", 110, 0),
    "argocd": ("argocd/argocd-original", 100, 0),
    "aws": ("amazonwebservices/amazonwebservices-original", 80, 0),
    "kafka": ("apachekafka/apachekafka-original", 60, 3),
    "jest": ("jest/jest-plain", 100, 0),
    "figma": ("figma/figma-original", 110, 0),
    "reactnative": ("reactnative/reactnative-original", 110, 0),
    "nextjs": ("nextjs/nextjs-original", 110, 0),
    "angular": ("angular/angular-original", 110, 0),
    "ollama": ("ollama/ollama-original", 100, 0),
    "githubactions": ("githubactions/githubactions-original", 110, 0),
    "gitlab": ("gitlab/gitlab-original", 110, 0),
    "prometheus": ("prometheus/prometheus-original", 110, 0),
    "grafana": ("grafana/grafana-original", 110, 0),
}
OUTLINE = (5, 2, 8, 255)


def pixelate(path, thr, dilate):
    png = cairosvg.svg2png(url=path, output_width=512, output_height=512)
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    bb = im.split()[3].point(lambda v: 255 if v > 20 else 0).getbbox()
    im = im.crop(bb)
    if dilate:
        r, g, b, a = im.split()
        a = a.filter(ImageFilter.MaxFilter(dilate * 2 + 1))
        rgb = im.convert("RGB").filter(ImageFilter.MaxFilter(1))
        # spread colour into the dilated area
        base = Image.new("RGBA", im.size)
        for k in range(dilate * 2 + 1, 0, -2):
            spread = im.filter(ImageFilter.MaxFilter(k)) if k > 1 else im
            base = Image.alpha_composite(base, Image.composite(spread, Image.new("RGBA", im.size), spread.split()[3]))
        base.putalpha(a)
        im = base
    w, h = im.size
    inner = N - 2
    s = inner / max(w, h)
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    small = im.resize((nw, nh), Image.BOX)
    mask = small.split()[3].point(lambda v: 255 if v >= thr else 0)
    rgb = small.convert("RGB").quantize(6, method=Image.Quantize.MEDIANCUT).convert("RGB")
    rgb.putalpha(mask)
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    out.paste(rgb, (1 + (inner - nw) // 2, 1 + (inner - nh) // 2), rgb)
    px = out.load()
    solid = [[px[x, y][3] > 0 for x in range(N)] for y in range(N)]
    for y in range(N):
        for x in range(N):
            if not solid[y][x] and any(
                0 <= x + dx < N and 0 <= y + dy < N and solid[y + dy][x + dx]
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
            ):
                px[x, y] = OUTLINE
    return out


def main(icons_dir):
    sheet = Image.new("RGBA", (N * len(ICONS), N), (0, 0, 0, 0))
    index = {}
    for i, (name, (f, thr, dil)) in enumerate(ICONS.items()):
        sheet.paste(pixelate(os.path.join(icons_dir, f + ".svg"), thr, dil), (i * N, 0))
        index[name] = i
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    sheet.save(os.path.join(HERE, "data", "icons.png"))
    with open(os.path.join(HERE, "data", "icons.json"), "w") as fh:
        json.dump({"size": N, "index": index}, fh, indent=1)
    print("wrote", len(index), "icons")


if __name__ == "__main__":
    main(sys.argv[1])
