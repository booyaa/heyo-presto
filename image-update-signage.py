#!/usr/bin/env python3
"""
Script to add "hello world" text in blue to signage-update.jpg
"""

from PIL import Image, ImageDraw, ImageFont
import os

def add_text_to_image():
    """Add blue 'hello world' text to signage-update.jpg"""
    
    # Check if the source image exists
    input_image_path = 'signage-update.jpg'
    if not os.path.exists(input_image_path):
        print(f"Error: {input_image_path} not found!")
        return False
    
    try:
        # Open the image
        image = Image.open(input_image_path)
        
        # Create a drawing context
        draw = ImageDraw.Draw(image)
        
        # Define text and color
        text = "hello world"
        text_color = (0, 0, 255)  # Blue color in RGB
        
        # Try to use a larger font, fall back to default if not available
        try:
            # Attempt to use a system font with a reasonable size
            font_size = 60
            font = ImageFont.truetype("arial.ttf", font_size)
        except (OSError, IOError):
            try:
                # Try alternative font names
                font = ImageFont.truetype("Arial.ttf", 60)
            except (OSError, IOError):
                try:
                    font = ImageFont.truetype("calibri.ttf", 60)
                except (OSError, IOError):
                    # Use default font if no TrueType fonts are found
                    font = ImageFont.load_default()
                    print("Using default font (TrueType fonts not found)")
        
        # Get image dimensions
        img_width, img_height = image.size
        
        # Calculate text size and position
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # Position text in the center of the image
        x = (img_width - text_width) // 2
        y = (img_height - text_height) // 2
        
        # Add text to image
        draw.text((x, y), text, fill=text_color, font=font)
        
        # Save the modified image
        image.save(input_image_path)
        print(f"Successfully added blue 'hello world' text to {input_image_path}")
        print(f"Text positioned at: ({x}, {y})")
        print(f"Image size: {img_width}x{img_height}")
        
        return True
        
    except Exception as e:
        print(f"Error processing image: {e}")
        return False

if __name__ == "__main__":
    success = add_text_to_image()
    if not success:
        exit(1)
