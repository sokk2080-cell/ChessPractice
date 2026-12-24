"""Coordinate mapping uses screenshot pixels, never desktop mouse coordinates."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Selection:
    width: int
    height: int
    display_width: int
    display_height: int
    origin_x: int = 0
    origin_y: int = 0

    def box(self, start, end):
        x1,x2=sorted((start[0],end[0])); y1,y2=sorted((start[1],end[1]))
        x1=max(0,min(self.display_width,x1)); x2=max(0,min(self.display_width,x2))
        y1=max(0,min(self.display_height,y1)); y2=max(0,min(self.display_height,y2))
        local=(round(x1*self.width/self.display_width),round(y1*self.height/self.display_height),round(x2*self.width/self.display_width),round(y2*self.height/self.display_height))
        w,h=local[2]-local[0],local[3]-local[1]
        if min(w,h)<80: raise ValueError('Select the entire board (at least 80 pixels).')
        if abs(w-h)>max(w,h)*.06: raise ValueError('Selection is not square. Select only the 8 × 8 board, excluding the frame and labels outside it.')
        return (local[0]+self.origin_x,local[1]+self.origin_y,local[2]+self.origin_x,local[3]+self.origin_y)

def crop_screen(image, origin, region):
    x,y=origin; a,b,c,d=region
    if not (0<=a-x<c-x<=image.width and 0<=b-y<d-y<=image.height):
        raise ValueError('Board selection is outside the current desktop. Select it again.')
    return image.crop((a-x,b-y,c-x,d-y))
