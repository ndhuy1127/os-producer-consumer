"""Render the report figures: draw each diagram on its own slide, export the
slides through PowerPoint and crop the white margins. The web page screenshot
is taken by capture_web.py.

    python docs/tools/build_figures.py      (Windows with Microsoft PowerPoint)
"""

import os
import subprocess
import sys

from PIL import Image, ImageChops
from pptx import Presentation
from pptx.util import Inches

sys.path.insert(0, os.path.dirname(__file__))
import drawing as d  # noqa: E402
import evidence  # noqa: E402

BUILD = os.path.join(os.path.dirname(__file__), "build")
FIGURES = os.path.join(BUILD, "figures")


def figure_specs():
    traces = evidence.traces()
    runs, _, orders, _ = evidence.free_distribution()
    pool = evidence.pool_trace("20-users-5-printers")
    overtaking, waiting = evidence.overtaking_jobs(pool["events"]), evidence.waiting_users(pool["events"])
    return [
        ("fig-pc-model", 9.0, 2.15, d.draw_pc_model),
        ("fig-printer-model", 9.0, 3.2, d.draw_printer_model),
        ("fig-architecture", 8.0, 4.6, d.draw_architecture),
        ("fig-ring-buffer", 9.0, 2.2, d.draw_ring_buffer),
        ("fig-ring-n-minus-1", 9.0, 2.3, d.draw_ring_n_minus_1),
        ("fig-semaphore-flow", 9.0, 2.6, d.draw_semaphore_flow),
        ("fig-lifecycle", 9.0, 2.3, d.draw_lifecycle),
        ("fig-job-lifecycle", 9.0, 3.0, d.draw_job_lifecycle),
        ("fig-timeline-full", 9.0, 3.4, lambda s, x, y, w, h: d.draw_timeline(s, x, y, w, h, traces["full"][1])),
        ("fig-timeline-free", 9.0, 3.4, lambda s, x, y, w, h: d.draw_timeline(s, x, y, w, h, traces["free"][1])),
        ("fig-free-orders", 8.0, 2.9, lambda s, x, y, w, h: d.draw_free_distribution(s, x, y, w, h, orders, runs)),
        ("fig-pool-model", 9.0, 3.3, d.draw_pool_model),
        ("fig-timeline-pool", 9.0, 4.6,
         lambda s, x, y, w, h: d.draw_pool_timeline(s, x, y, w, h, pool, overtaking, waiting)),
        ("fig-verification", 9.0, 2.9, d.draw_verification),
    ]


def crop(path, pad=24):
    image = Image.open(path).convert("RGB")
    background = Image.new("RGB", image.size, (255, 255, 255))
    bbox = ImageChops.difference(image, background).getbbox()
    if bbox:
        left, top, right, bottom = bbox
        image = image.crop((max(left - pad, 0), max(top - pad, 0),
                            min(right + pad, image.width), min(bottom + pad, image.height)))
    image.save(path)
    return image.size


def main():
    os.makedirs(FIGURES, exist_ok=True)
    presentation = Presentation()
    presentation.slide_width, presentation.slide_height = Inches(10), Inches(7.5)
    specs = figure_specs()
    for _, width, height, draw in specs:
        slide = presentation.slides.add_slide(presentation.slide_layouts[6])
        draw(slide, (10 - width) / 2, 0.5, width, height)
    deck = os.path.join(BUILD, "figures.pptx")
    presentation.save(deck)
    raw = os.path.join(BUILD, "figures-raw")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    os.path.join(os.path.dirname(__file__), "office_export.ps1"),
                    "pptx-png", deck, raw, "3000"], check=True)
    for index, (name, *_rest) in enumerate(specs, 1):
        source = os.path.join(raw, f"slide{index:02d}.png")
        target = os.path.join(FIGURES, f"{name}.png")
        os.replace(source, target)
        print(name, crop(target))


if __name__ == "__main__":
    main()
