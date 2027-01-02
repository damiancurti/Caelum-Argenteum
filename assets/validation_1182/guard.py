"""Keep the round shield over the chest, with the hand around an upright bar."""

from mathutils import Vector, Matrix
import bpy
from captain import X, Z


def orient(bone, rotation):
    # Use a world-space target relative to the bind frame, keeping joint length.
    bone.matrix = Matrix.Translation(bone.head) @ rotation.to_4x4() @ bone.bone.matrix_local.to_3x3().to_4x4()
    bpy.context.view_layer.update()


def point(bone, direction):
    axis = bone.bone.tail_local - bone.bone.head_local
    orient(bone, axis.rotation_difference(direction.normalized()).to_matrix())


def fit(rig, scene, clips, key_rotation):
    arm, forearm, hand = [rig.pose.bones[n] for n in ("upper_arm.L", "forearm.L", "hand.L")]
    for name, clip in clips.items():
        raised = name.startswith("Guard")
        if not raised and name not in (
            "IdleBreathing",
            "Walk",
            "Run",
            "Melee",
            "Missile",
            "Pain",
            "JumpPrepare",
            "Landing",
            "JumpAir",
            "Crouch",
        ):
            continue
        rig.animation_data.action = bpy.data.actions[name]
        keys = {}
        for frame in range(clip["frames"][-1] + 1):
            scene.frame_set(frame)
            # Follow the moving shoulder. The lower wrist can yield outwards.
            if raised:
                point(arm, Vector((12, -1.6, -20)))
                point(forearm, Vector((17, -10, 9)))
                normal = X
            else:
                # Keep clearance above the ground, even in the deep crouch.
                point(arm, Vector((5, 4, -22)))
                point(forearm, Vector((18, -1, 3 if name == "Crouch" else -11)))
                normal = Vector((1, 0.35, -0.18)).normalized()
            lateral = Z.cross(normal).normalized()
            up = normal.cross(lateral)
            # In bind space +X runs along the grip, -Z points out of the boss.
            orient(hand, Matrix((up, lateral, -normal)).transposed())
            keys[frame] = [b.matrix_basis.copy() for b in (arm, forearm, hand)]
        for frame, rotations in keys.items():
            for b, basis in zip((arm, forearm, hand), rotations, strict=True):
                b.matrix_basis = basis
                key_rotation(b, frame)
