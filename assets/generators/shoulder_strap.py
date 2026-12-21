"""Cross sections for a leather shoulder strap on either native model format."""

import numpy as np


def strap_sections(route, width, thickness):
    """Follow the outside normal from the breast to the shoulder, back and hip."""
    nodes = np.array(route, float)
    centers, outward = nodes[:, :3], nodes[:, 3:]
    tangent = np.gradient(centers, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    across = np.cross(outward, tangent)
    across /= np.linalg.norm(across, axis=1)[:, None]
    normal = np.cross(tangent, across)
    # Bevels catch light on the narrow edge, even on a side view.
    profile = [
        (-0.84, 1),
        (-1, 0.48),
        (-1, -0.5),
        (-0.84, -1),
        (0.84, -1),
        (1, -0.5),
        (1, 0.48),
        (0.84, 1),
    ]
    sections = np.stack(
        [
            centers + across * (u * width / 2) + normal * (v * thickness / 2)
            for u, v in profile
        ],
        axis=1,
    )
    assert np.isfinite(sections).all()
    return sections
