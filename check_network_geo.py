"""
Run this ONCE from your project root, locally (needs sumolib installed,
same env as your SUMO/TraCI setup). It tells you definitively whether
your network.net.xml has a real geo-projection or not.

Usage:
    python check_network_geo.py simulation/networks/chennai/gemini/network.net.xml
"""

import sys
import sumolib


def main(net_path):
    net = sumolib.net.readNet(net_path)

    has_proj = net.hasGeoProj()
    print(f"Network file       : {net_path}")
    print(f"Has real geo-proj? : {has_proj}")

    if not has_proj:
        print()
        print("!!! ROOT CAUSE FOUND !!!")
        print("This network has NO real-world projection attached.")
        print("traci.simulation.convertGeo() will return raw network")
        print("x/y coordinates (or nonsense), NOT real lat/lon.")
        print("That is why nothing renders on your pydeck map.")
        print()
        print("Fix: rebuild the network from OSM with netconvert so it")
        print("keeps its projParameter, e.g.:")
        print("  netconvert --osm-files map.osm -o network.net.xml \\")
        print("             --proj.utm  (or --proj.dhdn / your region's UTM zone)")
        print("Check the <location projParameter=...> in the .net.xml —")
        print('if it reads projParameter="!" that confirms no projection.')
        return

    # Has a projection -- sample a real point inside the network boundary
    xmin, ymin, xmax, ymax = net.getBoundary()
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    lon, lat = net.convertXY2LonLat(cx, cy)

    print(f"Network center (x,y): ({cx:.1f}, {cy:.1f})")
    print(f"Converted to lon,lat: ({lon:.6f}, {lat:.6f})")

    if -180 <= lon <= 180 and -90 <= lat <= 90 and 8 <= lat <= 14 and 76 <= lon <= 82:
        print()
        print("Looks correct for Tamil Nadu / Chennai. Geo-projection is fine —")
        print("the bug is NOT here. Move to Step 2 (check the live in-app debug")
        print("panel added to map_view.py).")
    else:
        print()
        print("!!! ROOT CAUSE LIKELY FOUND !!!")
        print("These lon/lat values are NOT in the Chennai region.")
        print("Your projection is attached but wrong/misconfigured, or your")
        print("network was built with a different real-world origin than")
        print("13.08N, 80.27E. Re-check the netconvert --proj flags used")
        print("when this network was generated.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python check_network_geo.py simulation/networks/chennai/gemini/network.net.xml")
        sys.exit(1)
    main(sys.argv[1])