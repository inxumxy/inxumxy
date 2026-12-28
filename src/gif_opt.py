"""Optimized GIF export: shared palette across frames (smaller, stable colors)."""
import sys, os
from PIL import Image
import game as G


def build(shared_colors=256, probe_indices=(0, 30, 61, 95, 130, 175, 200, 235)):
    frames = [G.grid_to_img(G.render_frame(i / G.FPS), 2) for i in range(G.NFRAMES)]
    # build master palette from a mosaic of representative frames
    w, h = frames[0].size
    cols = 2
    rows = (len(probe_indices) + 1) // 2
    mosaic = Image.new("RGB", (w * cols, h * rows))
    for k, idx in enumerate(probe_indices):
        mosaic.paste(frames[idx], ((k % cols) * w, (k // cols) * h))
    pal = mosaic.quantize(colors=shared_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pf = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in frames]
    return frames, pf, pal


def main():
    out = sys.argv[1]
    frames, pf, pal = build()
    pf[0].save(out, save_all=True, append_images=pf[1:], duration=int(1000 / G.FPS), loop=0, optimize=True, disposal=1)
    print("saved", out, os.path.getsize(out), "bytes")
    # also save a comparison PNG (frame 60 rgb vs quantized)
    idx = 61
    comp = Image.new("RGB", (960, 600))
    comp.paste(frames[idx], (0, 0))
    comp.paste(pf[idx].convert("RGB"), (0, 300))
    comp.save(os.path.join(os.path.dirname(out), "quant_compare.png"))
    pal.convert("RGB").save(os.path.join(os.path.dirname(out), "palette.png"))


if __name__ == "__main__":
    main()