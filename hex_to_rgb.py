# a small python script to convert a hex color code to an RGB tuple
import sys
colour=sys.argv[1] if len(sys.argv) > 1 else '#FFA501'

def hex_to_rgb(hex_code: str) -> tuple[int, int, int]:
    hex_code = hex_code.lstrip('#')
    return tuple(int(hex_code[i:i+2], 16) for i in (0, 2, 4))

print(hex_to_rgb(colour))  # (255, 165, 1)