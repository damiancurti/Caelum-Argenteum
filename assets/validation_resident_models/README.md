# Resident models, issue 978

The release comparison runs GZDoom on a private Windows desktop with audio disabled. Each test uses separate configurations and save directories. Supply absolute or relative paths to the independent game packages.

```powershell
python -B assets/validation_resident_models/check.py --game <5.18.41.ipk3> --candidate <5.18.42.ipk3> --out build/resident-978/native
python -B assets/validation_resident_models/check_equipment.py --game <5.18.41.ipk3> --candidate <5.18.42.ipk3> --out build/resident-978/equipment
python -B assets/validation_resident_models/check_hall.py --game <5.18.42.ipk3> --out build/resident-978/hall
python -B assets/validation_resident_models/portraits.py --game <5.18.42.ipk3> --out build/resident-978/portraits
```

The first test replaces just the original 2D pictures with a magenta marker. It calibrates against the previous release and checks the visible occupied area of each position in every new frame. The eight residents and prisoners, Palomo, the eight derived actor classes, four standalone presets and the human-controlled Palomo are exercised in their actual classes. The package check also resolves body and skin identity for each registered sprite/frame pair. The native gameplay comparison records attacks, spells, emotes and the entire fall. A 5.18.41 save made during the fall must display the final body of each actor after loading.

The equipment check uses the public companion equip/unequip operation, holds the camera and pose, and compares the actual image after each change. It checks both a previous-release save and a current save. The seven-model-family Tarot clones continue to use the player appearance system and its independent animation tracks.

In the ordinary animation hall, key **8** cycles through Argento, Caella, Ronnie, Rulo, the four prisoners and Palomo. Key **9** goes directly to Palomo. Left/right changes the demonstration and Space pauses it. The original hall evidence remains in `assets/validation_animation_hall/results.json`. This issue's hall run and model checks are recorded in `results.json`.
