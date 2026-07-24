import os
from PIL import Image, ImageDraw, ImageFont

def generate_schematic():
    # Setup image dimensions and dark theme colors
    width, height = 1200, 850
    img = Image.new("RGB", (width, height), "#0F172A") # Deep slate blue background
    draw = ImageDraw.Draw(img)
    
    # Try to load a font, fallback to default
    try:
        font_title = ImageFont.truetype("arial.ttf", 28)
        font_header = ImageFont.truetype("arial.ttf", 20)
        font_body = ImageFont.truetype("arial.ttf", 14)
        font_pin = ImageFont.truetype("arial.ttf", 12)
    except IOError:
        font_title = ImageFont.load_default()
        font_header = ImageFont.load_default()
        font_body = ImageFont.load_default()
        font_pin = ImageFont.load_default()

    # Draw Title
    draw.text((40, 30), "SCHEMATIC DIAGRAM: SMART GRAPEVINE SYSTEM", fill="#F8FAFC", font=font_title)
    draw.text((40, 70), "AIoT Challenge 2026 - Opsi A: Direct Serial Control", fill="#94A3B8", font=font_body)
    
    # ----------------------------------------------------
    # Component Coordinates (x, y, w, h)
    # ----------------------------------------------------
    # NodeMCU
    nodemcu_rect = (100, 180, 350, 680)
    # OLED SSD1306
    oled_rect = (550, 180, 750, 320)
    # Buzzer
    buzzer_rect = (550, 380, 750, 480)
    # Manual Button
    button_rect = (550, 540, 750, 640)
    # 4-Channel Relay Module
    relay_rect = (880, 180, 1130, 680)
    
    # ----------------------------------------------------
    # Draw Component Blocks
    # ----------------------------------------------------
    # 1. NodeMCU Block
    draw.rounded_rectangle(nodemcu_rect, radius=10, fill="#1E293B", outline="#38BDF8", width=3)
    draw.text((nodemcu_rect[0] + 50, nodemcu_rect[1] + 20), "NodeMCU ESP8266", fill="#38BDF8", font=font_header)
    draw.text((nodemcu_rect[0] + 45, nodemcu_rect[1] + 50), "(Digital Brain & Wifi)", fill="#64748B", font=font_body)
    
    # NodeMCU Pins Left
    pins_left = [
        ("A0", 250), ("GND", 290), ("VU (5V)", 330), ("D0 (GPIO16)", 370),
        ("D1 (SCL)", 410), ("D2 (SDA)", 450), ("D3 (GPIO0)", 490), ("D4 (GPIO2)", 530)
    ]
    for pin, y in pins_left:
        draw.rectangle((nodemcu_rect[0] - 10, y - 10, nodemcu_rect[0], y + 10), fill="#475569")
        draw.text((nodemcu_rect[0] + 15, y - 6), pin, fill="#E2E8F0", font=font_pin)
        
    # NodeMCU Pins Right
    pins_right = [
        ("3V3", 250), ("GND", 290), ("TX (GPIO1)", 330), ("RX (GPIO3)", 370),
        ("D5 (GPIO14)", 410), ("D6 (GPIO12)", 450), ("D7 (GPIO13)", 490), ("D8 (GPIO15)", 530)
    ]
    for pin, y in pins_right:
        draw.rectangle((nodemcu_rect[2], y - 10, nodemcu_rect[2] + 10, y + 10), fill="#475569")
        draw.text((nodemcu_rect[2] - 85, y - 6), pin, fill="#E2E8F0", font=font_pin)

    # 2. OLED SSD1306 Block
    draw.rounded_rectangle(oled_rect, radius=8, fill="#1E293B", outline="#A855F7", width=2)
    draw.text((oled_rect[0] + 30, oled_rect[1] + 15), "OLED SSD1306", fill="#A855F7", font=font_header)
    draw.text((oled_rect[0] + 40, oled_rect[1] + 40), "(I2C 128x64)", fill="#64748B", font=font_body)
    
    # OLED Pins
    oled_pins = [("VCC", 230), ("GND", 250), ("SCL", 270), ("SDA", 290)]
    for pin, y in oled_pins:
        draw.rectangle((oled_rect[0] - 10, y - 6, oled_rect[0], y + 6), fill="#475569")
        draw.text((oled_rect[0] + 10, y - 6), pin, fill="#E2E8F0", font=font_pin)

    # 3. Active Buzzer Block
    draw.rounded_rectangle(buzzer_rect, radius=8, fill="#1E293B", outline="#F59E0B", width=2)
    draw.text((buzzer_rect[0] + 45, buzzer_rect[1] + 15), "BUZZER", fill="#F59E0B", font=font_header)
    draw.text((buzzer_rect[0] + 45, buzzer_rect[1] + 40), "(Alarm Alert)", fill="#64748B", font=font_body)
    
    # Buzzer Pins
    buzzer_pins = [("VCC (+)", 415), ("GND (-)", 445)]
    for pin, y in buzzer_pins:
        draw.rectangle((buzzer_rect[0] - 10, y - 6, buzzer_rect[0], y + 6), fill="#475569")
        draw.text((buzzer_rect[0] + 10, y - 6), pin, fill="#E2E8F0", font=font_pin)

    # 4. Cycle Button Block
    draw.rounded_rectangle(button_rect, radius=8, fill="#1E293B", outline="#EC4899", width=2)
    draw.text((button_rect[0] + 40, button_rect[1] + 15), "PUSH BUTTON", fill="#EC4899", font=font_header)
    draw.text((button_rect[0] + 35, button_rect[1] + 40), "(Manual Override)", fill="#64748B", font=font_body)
    
    # Button Pins
    button_pins = [("PIN", 575), ("GND", 605)]
    for pin, y in button_pins:
        draw.rectangle((button_rect[0] - 10, y - 6, button_rect[0], y + 6), fill="#475569")
        draw.text((button_rect[0] + 10, y - 6), pin, fill="#E2E8F0", font=font_pin)

    # 5. 4-Channel Relay Block
    draw.rounded_rectangle(relay_rect, radius=10, fill="#064E3B", outline="#10B981", width=3)
    draw.text((relay_rect[0] + 40, relay_rect[1] + 20), "4-CHANNEL RELAY", fill="#10B981", font=font_header)
    draw.text((relay_rect[0] + 50, relay_rect[1] + 50), "(Otot Mekanis)", fill="#A7F3D0", font=font_body)
    
    # Relay Pins Left (Inputs)
    relay_pins_in = [
        ("VCC", 250), ("GND", 290), ("IN1 (Rot)", 330),
        ("IN2 (ESCA)", 370), ("IN3 (Heal)", 410), ("IN4 (Blig)", 450)
    ]
    for pin, y in relay_pins_in:
        draw.rectangle((relay_rect[0] - 10, y - 10, relay_rect[0], y + 10), fill="#047857")
        draw.text((relay_rect[0] + 15, y - 6), pin, fill="#E2E8F0", font=font_pin)

    # Relay Switches Right (Outputs)
    relays = [
        ("Relay 1: Fungicide A (Black Rot)", 500, "#EF4444"),
        ("Relay 2: Fungicide B (ESCA)", 540, "#F59E0B"),
        ("Relay 3: Irrigation (Healthy)", 580, "#10B981"),
        ("Relay 4: Fungicide C (Leaf Blight)", 620, "#38BDF8")
    ]
    for name, y, color in relays:
        draw.text((relay_rect[0] + 15, y - 6), name, fill=color, font=font_pin)
        draw.rectangle((relay_rect[2], y - 8, relay_rect[2] + 10, y + 8), fill="#047857")

    # ----------------------------------------------------
    # Draw Wiring Connections (Lines)
    # ----------------------------------------------------
    # Wire colors: Red=VCC/Power, Black=GND, Yellow=I2C SCL, Orange=I2C SDA, Colors=Signals
    
    # VCC Connections (VU 5V to Relay, OLED/Buzzer to 3V3)
    # VU (5V) (NodeMCU Left D2/y=330) -> Relay VCC (y=250)
    draw.line([(90, 330), (60, 330), (60, 140), (840, 140), (840, 250), (870, 250)], fill="#EF4444", width=3) # VCC 5V
    # 3V3 (NodeMCU Right D2/y=250) -> OLED VCC (y=230)
    draw.line([(360, 250), (480, 250), (480, 230), (540, 230)], fill="#F87171", width=2) # 3V3 to OLED VCC
    # 3V3 -> Buzzer VCC (y=415)
    draw.line([(480, 250), (480, 415), (540, 415)], fill="#F87171", width=2) # 3V3 to Buzzer VCC

    # GND Connections (NodeMCU GND D2/y=290 -> OLED GND y=250, Buzzer GND y=445, Button GND y=605, Relay GND y=290)
    draw.line([(90, 290), (40, 290), (40, 780), (820, 780), (820, 290), (870, 290)], fill="#64748B", width=3) # Main GND bus
    # OLED GND
    draw.line([(540, 250), (500, 250), (500, 290), (40, 290)], fill="#64748B", width=2)
    # Buzzer GND
    draw.line([(540, 445), (500, 445), (500, 500), (40, 500)], fill="#64748B", width=2)
    # Button GND
    draw.line([(540, 605), (500, 605), (500, 605), (40, 605)], fill="#64748B", width=2)

    # I2C Communication Wires (OLED)
    # D1 (SCL, y=410) -> OLED SCL (y=270)
    draw.line([(90, 410), (70, 410), (70, 270), (540, 270)], fill="#F59E0B", width=2)
    # D2 (SDA, y=450) -> OLED SDA (y=290)
    draw.line([(90, 450), (80, 450), (80, 290), (540, 290)], fill="#F59E0B", width=2, joint="round")

    # Actuator Signal Wires
    # Relay 1: D3 (GPIO0, y=490) -> Relay IN1 (y=330)
    draw.line([(90, 490), (90, 490), (90, 330), (520, 330), (520, 310), (800, 310), (800, 330), (870, 330)], fill="#EF4444", width=2)
    # Relay 2: D4 (GPIO2, y=530) -> Relay IN2 (y=370)
    draw.line([(90, 530), (80, 530), (80, 350), (810, 350), (810, 370), (870, 370)], fill="#F59E0B", width=2)
    # Relay 3: D5 (GPIO14, y=411 right side) -> Relay IN3 (y=410)
    draw.line([(360, 410), (400, 410), (400, 340), (830, 340), (830, 410), (870, 410)], fill="#10B981", width=2)
    # Relay 4: D6 (GPIO12, y=450 right side) -> Relay IN4 (y=450)
    draw.line([(360, 450), (410, 450), (410, 360), (850, 360), (850, 450), (870, 450)], fill="#38BDF8", width=2)

    # Buzzer Control: D7 (GPIO13, y=490 right side) -> Buzzer Control Pin / GND (we use D7 for signal pin in code)
    # D7 -> Buzzer Signal (let's wire to Buzzer Positive/Negative)
    # In NodeMCU code, Buzzer is connected to D7 (GPIO13) and GND. So D7 provides active high signal.
    # Positive terminal (y=415) connects to D7 instead of 3V3 in our pin budget. Let's redirect D7 to y=415
    draw.line([(360, 490), (440, 490), (440, 415), (540, 415)], fill="#A855F7", width=2)

    # Push Button Control: D0 (GPIO16, y=370 left side) -> Button Signal Pin (y=575)
    # D0 -> Button PIN (y=575)
    draw.line([(90, 370), (50, 370), (50, 575), (540, 575)], fill="#EC4899", width=2)

    # Draw indicator dots at connections
    def draw_dot(coord):
        draw.ellipse((coord[0]-4, coord[1]-4, coord[0]+4, coord[1]+4), fill="#38BDF8")
    
    # VCC / GND intersections
    draw_dot((480, 250))
    draw_dot((500, 290))
    draw_dot((500, 445))

    # Legend / Safety Notice
    draw.rectangle((40, 720, 1130, 810), fill="#1E293B", outline="#F43F5E", width=2)
    draw.text((60, 735), "IMPORTANT SAFETY WARNING:", fill="#F43F5E", font=font_header)
    draw.text((60, 765), "Do NOT use AC 220V household electricity. Only use low voltage DC (5V - 12V) powered by USB or external DC power supply.", fill="#E2E8F0", font=font_body)
    draw.text((60, 785), "LEDs are used to simulate real actuators. Ensure resistors (220-330 Ohm) are connected in series with indicators.", fill="#94A3B8", font=font_body)

    # Save Image
    os.makedirs(os.path.dirname("aiot_system/"), exist_ok=True)
    img.save("aiot_system/schematic.png")
    print("Schematic diagram successfully saved to aiot_system/schematic.png")

if __name__ == "__main__":
    generate_schematic()
