#!/bin/bash
# Downloads the scene's models (1k .blend) and textures (2k jpg) from Poly Haven (CC0) into
# render/assets. Skips what is already there. Uses curl: Python's own TLS fails on some Macs.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
models=(Camera_01 cardboard_box_01 decorative_book_set_01 drawer_cabinet hand_truck long_life_food
  modern_arm_chair_01 modern_ceiling_lamp_01 modern_coffee_table_02 office_notepads plastic_crate_01
  potted_plant_01 potted_plant_02 potted_plant_04 russian_food_cans_01 sofa_02 stationery_supplies
  steel_frame_shelves_01 wooden_crate_02 wooden_display_shelves_01)
textures=(laminate_floor_02 grey_oak_veneer_01 marble_01 concrete_floor_02 asphalt_floor)
get() { [ -s "$2" ] || { mkdir -p "$(dirname "$2")"; curl -sf -A ghostaff-render "$1" -o "$2"; }; }
for kind in ph tex; do
  dest="$here/assets/$kind"
  if [ $kind = ph ]; then ids=("${models[@]}"); res=1k; else ids=("${textures[@]}"); res=2k; fi
  for i in "${ids[@]}"; do get "https://api.polyhaven.com/files/$i" "$dest/files/$i.json"; done
  python3 -I "$here/fetch.py" $kind "$dest" $res "${ids[@]}" | while read -r url path; do get "$url" "$path"; done
done
echo "assets in $here/assets"
