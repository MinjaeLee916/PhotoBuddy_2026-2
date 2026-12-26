# CAD source and reproducibility

R22/R23 design source archive: shaft/hub, temporary lock pin, body, assembly-fit and documentation scripts. Not a turnkey fabrication package.

- [New drivetrain STL](../Lower_Drive/STL_New), [new lift parts](../Camera_Lift/STL_New), [assembly models and recorded checks](../Assembly/README.md).
- Original unchanged R22 STL (~315 MB), P1S plates, full lift 3MF (~53 MB), some intermediate meshes and fonts are not published.

The [requirements list](requirements.txt) includes known dependencies; versions and full regeneration have not been independently reproduced.

From this directory, example component-generator commands:

```bash
python -m pip install -r requirements.txt
python R23_new/wheel_hub/gen_long.py ./out/hub
python R23_new/lock_pin/gen_pin.py ./out/lock
python R23_new/front_ext/gen_ext.py ./out/front_ext
```

The corrected front-extension generator produces robot-coordinate meshes needed by the canonical assembly checker:

```bash
PB_R23_EXT_DIR="$PWD/out/front_ext" PB_R23_CHECK_OUT="$PWD/out/check" python R23_new/assembly_check_v2/asm.py
```

These commands describe the input contract, not newly validated runs. The checker defaults to the published LD20 meshes; PB_R23_HUB_DIR can override that location. Re-running corrected geometry is not an exact reproduction of the archived December 12 report. Other historical render/manual scripts retain build-environment paths and require original intermediate inputs and fonts. Mesh checks do not establish physical strength, tolerance or safety.
