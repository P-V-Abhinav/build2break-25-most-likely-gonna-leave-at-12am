#!/usr/bin/env python3
"""
Handwritten Letter Generator
Creates realistic handwritten letter strokes algorithmically
"""

import math
import random


class HandwrittenLetterGenerator:
    """Generate handwritten-style letter strokes"""
    
    def __init__(self, jitter=3):
        self.jitter = jitter  # Add slight randomness for natural look
    
    def add_jitter(self, points):
        """Add slight randomness to make it look handwritten"""
        jittered = []
        for x, y in points:
            jx = x + random.uniform(-self.jitter, self.jitter)
            jy = y + random.uniform(-self.jitter, self.jitter)
            jittered.append([jx, jy])
        return jittered
    
    def interpolate_points(self, points, num_points=20):
        """Add intermediate points for smoother curves"""
        if len(points) < 2:
            return points
        
        result = []
        for i in range(len(points) - 1):
            x1, y1 = points[i]
            x2, y2 = points[i + 1]
            
            for j in range(num_points):
                t = j / num_points
                x = x1 + (x2 - x1) * t
                y = y1 + (y2 - y1) * t
                result.append([x, y])
        
        result.append(points[-1])
        return result
    
    def get_letter(self, letter, x, y, size=200):
        """Get handwritten stroke path for a letter"""
        letter = letter.upper()
        
        # Letter definitions as stroke paths
        letters = {
            'A': self._draw_A,
            'B': self._draw_B,
            'C': self._draw_C,
            'D': self._draw_D,
            'E': self._draw_E,
            'F': self._draw_F,
            'G': self._draw_G,
            'H': self._draw_H,
            'I': self._draw_I,
            'J': self._draw_J,
            'K': self._draw_K,
            'L': self._draw_L,
            'M': self._draw_M,
            'N': self._draw_N,
            'O': self._draw_O,
            'P': self._draw_P,
            'Q': self._draw_Q,
            'R': self._draw_R,
            'S': self._draw_S,
            'T': self._draw_T,
            'U': self._draw_U,
            'V': self._draw_V,
            'W': self._draw_W,
            'X': self._draw_X,
            'Y': self._draw_Y,
            'Z': self._draw_Z,
            '0': self._draw_0,
            '1': self._draw_1,
            '2': self._draw_2,
            '3': self._draw_3,
            '4': self._draw_4,
            '5': self._draw_5,
            '6': self._draw_6,
            '7': self._draw_7,
            '8': self._draw_8,
            '9': self._draw_9,
        }
        
        if letter in letters:
            points = letters[letter](size)
            # Translate to position
            points = [[px + x, py + y] for px, py in points]
            # Add jitter for handwritten look
            points = self.add_jitter(points)
            # Interpolate for smoothness
            points = self.interpolate_points(points, 15)
            return points
        else:
            # Fallback - simple vertical line
            return [[x, y - size/2], [x, y + size/2]]
    
    # Letter definitions (centered at origin)
    
    def _draw_A(self, size):
        w, h = size * 0.6, size
        return [
            [-w/2, h/2],
            [0, -h/2],
            [w/2, h/2],
            # Crossbar
            [-w/4, 0],
            [w/4, 0]
        ]
    
    def _draw_B(self, size):
        w, h = size * 0.5, size
        return [
            [-w/2, -h/2],
            [-w/2, h/2],
            [w/3, h/2],
            [w/2, h/3],
            [w/2, h/6],
            [w/3, 0],
            [-w/2, 0],
            [w/3, 0],
            [w/2, -h/6],
            [w/2, -h/3],
            [w/3, -h/2],
            [-w/2, -h/2]
        ]
    
    def _draw_C(self, size):
        w, h = size * 0.6, size
        points = []
        for angle in range(-30, 210, 20):
            rad = math.radians(angle)
            x = w/2 * math.cos(rad)
            y = h/2 * math.sin(rad)
            points.append([x, y])
        return points
    
    def _draw_D(self, size):
        w, h = size * 0.6, size
        points = [[-w/2, -h/2], [-w/2, h/2]]
        for angle in range(90, -90, -15):
            rad = math.radians(angle)
            x = -w/2 + w/2 * (1 + math.cos(rad))
            y = h/2 * math.sin(rad)
            points.append([x, y])
        points.append([-w/2, -h/2])
        return points
    
    def _draw_E(self, size):
        w, h = size * 0.5, size
        return [
            [w/2, -h/2],
            [-w/2, -h/2],
            [-w/2, 0],
            [w/3, 0],
            [-w/2, 0],
            [-w/2, h/2],
            [w/2, h/2]
        ]
    
    def _draw_F(self, size):
        w, h = size * 0.5, size
        return [
            [w/2, -h/2],
            [-w/2, -h/2],
            [-w/2, 0],
            [w/3, 0],
            [-w/2, 0],
            [-w/2, h/2]
        ]
    
    def _draw_G(self, size):
        w, h = size * 0.6, size
        points = []
        for angle in range(-30, 210, 20):
            rad = math.radians(angle)
            x = w/2 * math.cos(rad)
            y = h/2 * math.sin(rad)
            points.append([x, y])
        points.extend([[0, 0], [w/2, 0]])
        return points
    
    def _draw_H(self, size):
        w, h = size * 0.6, size
        return [
            [-w/2, -h/2],
            [-w/2, h/2],
            [-w/2, 0],
            [w/2, 0],
            [w/2, -h/2],
            [w/2, h/2]
        ]
    
    def _draw_I(self, size):
        w, h = size * 0.3, size
        return [
            [-w/2, -h/2],
            [w/2, -h/2],
            [0, -h/2],
            [0, h/2],
            [-w/2, h/2],
            [w/2, h/2]
        ]
    
    def _draw_J(self, size):
        w, h = size * 0.5, size
        points = [[w/2, -h/2], [w/2, h/3]]
        for angle in range(0, 180, 20):
            rad = math.radians(angle)
            x = w/4 + w/4 * math.cos(rad)
            y = h/3 + h/6 * math.sin(rad)
            points.append([x, y])
        return points
    
    def _draw_K(self, size):
        w, h = size * 0.6, size
        return [
            [-w/2, -h/2],
            [-w/2, h/2],
            [-w/2, 0],
            [w/2, -h/2],
            [-w/2, 0],
            [w/2, h/2]
        ]
    
    def _draw_L(self, size):
        w, h = size * 0.5, size
        return [
            [-w/2, -h/2],
            [-w/2, h/2],
            [w/2, h/2]
        ]
    
    def _draw_M(self, size):
        w, h = size * 0.7, size
        return [
            [-w/2, h/2],
            [-w/2, -h/2],
            [0, h/4],
            [w/2, -h/2],
            [w/2, h/2]
        ]
    
    def _draw_N(self, size):
        w, h = size * 0.6, size
        return [
            [-w/2, h/2],
            [-w/2, -h/2],
            [w/2, h/2],
            [w/2, -h/2]
        ]
    
    def _draw_O(self, size):
        w, h = size * 0.6, size
        points = []
        for angle in range(0, 360, 15):
            rad = math.radians(angle)
            x = w/2 * math.cos(rad)
            y = h/2 * math.sin(rad)
            points.append([x, y])
        points.append(points[0])
        return points
    
    def _draw_P(self, size):
        w, h = size * 0.5, size
        points = [[-w/2, h/2], [-w/2, -h/2]]
        for angle in range(-90, 90, 20):
            rad = math.radians(angle)
            x = -w/2 + w/2 * (1 + math.cos(rad))
            y = -h/4 + h/4 * math.sin(rad)
            points.append([x, y])
        points.append([-w/2, 0])
        return points
    
    def _draw_Q(self, size):
        w, h = size * 0.6, size
        points = []
        for angle in range(0, 360, 15):
            rad = math.radians(angle)
            x = w/2 * math.cos(rad)
            y = h/2 * math.sin(rad)
            points.append([x, y])
        points.extend([[0, h/4], [w/2, h/2]])
        return points
    
    def _draw_R(self, size):
        w, h = size * 0.5, size
        points = [[-w/2, h/2], [-w/2, -h/2]]
        for angle in range(-90, 90, 20):
            rad = math.radians(angle)
            x = -w/2 + w/2 * (1 + math.cos(rad))
            y = -h/4 + h/4 * math.sin(rad)
            points.append([x, y])
        points.extend([[-w/2, 0], [w/2, h/2]])
        return points
    
    def _draw_S(self, size):
        w, h = size * 0.5, size
        points = []
        # Top curve
        for angle in range(-60, 180, 30):
            rad = math.radians(angle)
            x = w/4 * math.cos(rad)
            y = -h/4 + h/4 * math.sin(rad)
            points.append([x, y])
        # Bottom curve
        for angle in range(180, -60, -30):
            rad = math.radians(angle)
            x = -w/4 * math.cos(rad)
            y = h/4 + h/4 * math.sin(rad)
            points.append([x, y])
        return points
    
    def _draw_T(self, size):
        w, h = size * 0.6, size
        return [
            [-w/2, -h/2],
            [w/2, -h/2],
            [0, -h/2],
            [0, h/2]
        ]
    
    def _draw_U(self, size):
        w, h = size * 0.6, size
        points = [[-w/2, -h/2], [-w/2, h/3]]
        for angle in range(180, 0, -20):
            rad = math.radians(angle)
            x = w/2 * math.cos(rad)
            y = h/3 + h/6 * math.sin(rad)
            points.append([x, y])
        points.append([w/2, -h/2])
        return points
    
    def _draw_V(self, size):
        w, h = size * 0.6, size
        return [
            [-w/2, -h/2],
            [0, h/2],
            [w/2, -h/2]
        ]
    
    def _draw_W(self, size):
        w, h = size * 0.8, size
        return [
            [-w/2, -h/2],
            [-w/4, h/2],
            [0, -h/4],
            [w/4, h/2],
            [w/2, -h/2]
        ]
    
    def _draw_X(self, size):
        w, h = size * 0.6, size
        return [
            [-w/2, -h/2],
            [w/2, h/2],
            [0, 0],
            [-w/2, h/2],
            [w/2, -h/2]
        ]
    
    def _draw_Y(self, size):
        w, h = size * 0.6, size
        return [
            [-w/2, -h/2],
            [0, 0],
            [w/2, -h/2],
            [0, 0],
            [0, h/2]
        ]
    
    def _draw_Z(self, size):
        w, h = size * 0.6, size
        return [
            [-w/2, -h/2],
            [w/2, -h/2],
            [-w/2, h/2],
            [w/2, h/2]
        ]
    
    def _draw_0(self, size):
        return self._draw_O(size)
    
    def _draw_1(self, size):
        w, h = size * 0.3, size
        return [
            [-w/2, -h/3],
            [0, -h/2],
            [0, h/2]
        ]
    
    def _draw_2(self, size):
        w, h = size * 0.5, size
        points = []
        for angle in range(-90, 90, 30):
            rad = math.radians(angle)
            x = w/2 * math.cos(rad)
            y = -h/4 + h/4 * math.sin(rad)
            points.append([x, y])
        points.extend([[-w/2, h/2], [w/2, h/2]])
        return points
    
    def _draw_3(self, size):
        w, h = size * 0.5, size
        points = [[-w/2, -h/2], [w/2, -h/2]]
        for angle in range(-90, 90, 30):
            rad = math.radians(angle)
            x = w/4 + w/4 * math.cos(rad)
            y = -h/4 + h/4 * math.sin(rad)
            points.append([x, y])
        for angle in range(-90, 90, 30):
            rad = math.radians(angle)
            x = w/4 + w/4 * math.cos(rad)
            y = h/4 + h/4 * math.sin(rad)
            points.append([x, y])
        points.append([-w/2, h/2])
        return points
    
    def _draw_4(self, size):
        w, h = size * 0.6, size
        return [
            [w/3, -h/2],
            [-w/2, h/4],
            [w/2, h/4],
            [w/3, h/4],
            [w/3, h/2]
        ]
    
    def _draw_5(self, size):
        w, h = size * 0.5, size
        points = [[w/2, -h/2], [-w/2, -h/2], [-w/2, 0]]
        for angle in range(180, 0, -30):
            rad = math.radians(angle)
            x = w/4 * math.cos(rad)
            y = h/4 + h/4 * math.sin(rad)
            points.append([x, y])
        return points
    
    def _draw_6(self, size):
        w, h = size * 0.5, size
        points = [[w/3, -h/2]]
        for angle in range(-90, 270, 20):
            rad = math.radians(angle)
            x = w/4 * math.cos(rad)
            y = h/4 + h/4 * math.sin(rad)
            points.append([x, y])
        return points
    
    def _draw_7(self, size):
        w, h = size * 0.5, size
        return [
            [-w/2, -h/2],
            [w/2, -h/2],
            [0, h/2]
        ]
    
    def _draw_8(self, size):
        w, h = size * 0.5, size
        points = []
        for angle in range(0, 360, 30):
            rad = math.radians(angle)
            x = w/3 * math.cos(rad)
            y = -h/4 + h/4 * math.sin(rad)
            points.append([x, y])
        for angle in range(0, 360, 30):
            rad = math.radians(angle)
            x = w/3 * math.cos(rad)
            y = h/4 + h/4 * math.sin(rad)
            points.append([x, y])
        return points
    
    def _draw_9(self, size):
        w, h = size * 0.5, size
        points = []
        for angle in range(-90, 270, 20):
            rad = math.radians(angle)
            x = w/4 * math.cos(rad)
            y = -h/4 + h/4 * math.sin(rad)
            points.append([x, y])
        points.append([w/4, h/2])
        return points


if __name__ == "__main__":
    # Test the generator
    gen = HandwrittenLetterGenerator()
    
    test_word = "HELLO"
    x_pos = 100
    
    for letter in test_word:
        path = gen.get_letter(letter, x_pos, 500, 200)
        print(f"{letter}: {len(path)} points")
        x_pos += 120