/**
 * SMART GRAPEVINE DISEASE MONITORING & TREATMENT SYSTEM
 * AIoT Challenge 2026 - Arduino Controller for NodeMCU (ESP8266/ESP32)
 * 
 * Features:
 * - Dual compatibility (ESP8266 and ESP32)
 * - 4-Channel Relay Control with configurable active state (Active Low/High)
 * - I2C OLED display status monitoring (Adafruit SSD1306)
 * - Active Buzzer notifications with distinct alert tones
 * - Single-button manual override cycle mode (AI control vs manual toggle)
 * - Real-time Serial JSON telemetry feedback to Python
 */

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

// ==========================================
// CONFIGURATION & PIN DEFINITIONS
// ==========================================

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET    -1
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

// Select Active Low for typical 4-channel relay boards
#define RELAY_ACTIVE_LOW true 

#if defined(ARDUINO_ARCH_ESP32)
  // ESP32 Pins
  #define RELAY1_PIN   23  // Black Rot
  #define RELAY2_PIN   22  // ESCA
  #define RELAY3_PIN   21  // Healthy
  #define RELAY4_PIN   19  // Leaf Blight
  #define BUZZER_PIN   18  // Active Buzzer
  #define BUTTON_PIN   17  // Manual Cycle Button
  #define SDA_PIN      21  // ESP32 default SDA
  #define SCL_PIN      22  // ESP32 default SCL
#else
  // NodeMCU ESP8266 Pins
  #define RELAY1_PIN   0   // D3 (GPIO0) - Black Rot
  #define RELAY2_PIN   2   // D4 (GPIO2) - ESCA
  #define RELAY3_PIN   14  // D5 (GPIO14) - Healthy
  #define RELAY4_PIN   12  // D6 (GPIO12) - Leaf Blight
  #define BUZZER_PIN   13  // D7 (GPIO13) - Active Buzzer
  #define BUTTON_PIN   16  // D0 (GPIO16) - Manual Cycle Button
#endif

// ==========================================
// SYSTEM STATE VARIABLES
// ==========================================

enum SystemMode {
  MODE_AI,
  MODE_MANUAL_R1,
  MODE_MANUAL_R2,
  MODE_MANUAL_R3,
  MODE_MANUAL_R4,
  MODE_MANUAL_OFF,
  MODE_MANUAL_ALL_ON
};

SystemMode currentMode = MODE_AI;
bool relayStates[4] = {false, false, false, false};
String currentClass = "STANDBY";
float currentConfidence = 0.0;
unsigned long lastDebounceTime = 0;
unsigned long debounceDelay = 250; // Button debounce delay in ms
bool lastButtonState = HIGH;

// ==========================================
// HELPER FUNCTIONS: RELAY CONTROL
// ==========================================

void setRelay(int relayIdx, bool state) {
  relayStates[relayIdx] = state;
  int pin = 0;
  switch (relayIdx) {
    case 0: pin = RELAY1_PIN; break;
    case 1: pin = RELAY2_PIN; break;
    case 2: pin = RELAY3_PIN; break;
    case 3: pin = RELAY4_PIN; break;
  }
  
  if (RELAY_ACTIVE_LOW) {
    digitalWrite(pin, state ? LOW : HIGH);
  } else {
    digitalWrite(pin, state ? HIGH : LOW);
  }
}

void setAllRelays(bool state1, bool state2, bool state3, bool state4) {
  setRelay(0, state1);
  setRelay(1, state2);
  setRelay(2, state3);
  setRelay(3, state4);
}

// ==========================================
// HELPER FUNCTIONS: BUZZER ALARMS
// ==========================================

void triggerBuzzerPattern(int pattern) {
  switch (pattern) {
    case 1: // Healthy: Single short beep
      digitalWrite(BUZZER_PIN, HIGH);
      delay(80);
      digitalWrite(BUZZER_PIN, LOW);
      break;
      
    case 2: // Black Rot: Fast double beep
      for (int i = 0; i < 2; i++) {
        digitalWrite(BUZZER_PIN, HIGH);
        delay(60);
        digitalWrite(BUZZER_PIN, LOW);
        delay(60);
      }
      break;
      
    case 3: // ESCA: Triple beep
      for (int i = 0; i < 3; i++) {
        digitalWrite(BUZZER_PIN, HIGH);
        delay(50);
        digitalWrite(BUZZER_PIN, LOW);
        delay(50);
      }
      break;
      
    case 4: // Leaf Blight: Single long warning beep
      digitalWrite(BUZZER_PIN, HIGH);
      delay(300);
      digitalWrite(BUZZER_PIN, LOW);
      break;
  }
}

// ==========================================
// HELPER FUNCTIONS: OLED DISPLAY
// ==========================================

void updateOLED() {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  
  // Header
  display.setCursor(0, 0);
  display.print("--- AIoT MONITOR ---");
  
  // Mode info
  display.setCursor(0, 15);
  display.print("MODE: ");
  if (currentMode == MODE_AI) {
    display.print("AI CONTROL");
  } else {
    display.print("MANUAL OVERRIDE");
  }
  
  // Detection status
  display.setCursor(0, 28);
  if (currentMode == MODE_AI) {
    display.print("CLASS: ");
    display.println(currentClass);
    display.setCursor(0, 38);
    display.print("CONF : ");
    display.print(currentConfidence * 100.0, 1);
    display.println("%");
  } else {
    display.print("STATE: ");
    switch (currentMode) {
      case MODE_MANUAL_R1: display.println("Relay 1 ON (Black Rot)"); break;
      case MODE_MANUAL_R2: display.println("Relay 2 ON (ESCA)"); break;
      case MODE_MANUAL_R3: display.println("Relay 3 ON (Healthy)"); break;
      case MODE_MANUAL_R4: display.println("Relay 4 ON (Leaf Blight)"); break;
      case MODE_MANUAL_OFF: display.println("All Relays OFF"); break;
      case MODE_MANUAL_ALL_ON: display.println("TEST MODE (All ON)"); break;
      default: display.println("Standby");
    }
  }
  
  // Visual Relay State Indicators
  display.setCursor(0, 52);
  display.print("R1:"); display.print(relayStates[0] ? "ON" : "OFF");
  display.print(" R2:"); display.print(relayStates[1] ? "ON" : "OFF");
  display.print(" R3:"); display.print(relayStates[2] ? "ON" : "OFF");
  display.print(" R4:"); display.print(relayStates[3] ? "ON" : "OFF");
  
  display.display();
}

// ==========================================
// HELPER FUNCTIONS: TELEMETRY
// ==========================================

void sendTelemetry() {
  // Output JSON telemetry back to Python
  Serial.print("{\"mode\":\"");
  Serial.print(currentMode == MODE_AI ? "AI" : "MANUAL");
  Serial.print("\",\"relays\":[");
  Serial.print(relayStates[0] ? "1" : "0"); Serial.print(",");
  Serial.print(relayStates[1] ? "1" : "0"); Serial.print(",");
  Serial.print(relayStates[2] ? "1" : "0"); Serial.print(",");
  Serial.print(relayStates[3] ? "1" : "0");
  Serial.print("],\"class\":\"");
  Serial.print(currentClass);
  Serial.print("\",\"conf\":");
  Serial.print(currentConfidence, 2);
  Serial.println("}");
}

// ==========================================
// ARDUINO SETUP & LOOP
// ==========================================

void setup() {
  Serial.begin(115200);
  while (!Serial) {
    ; // Wait for serial port to connect (needed for native USB)
  }

  // Setup Relay Pins
  pinMode(RELAY1_PIN, OUTPUT);
  pinMode(RELAY2_PIN, OUTPUT);
  pinMode(RELAY3_PIN, OUTPUT);
  pinMode(RELAY4_PIN, OUTPUT);
  
  // Set initial relay states (OFF)
  setAllRelays(false, false, false, false);

  // Setup Buzzer and Button
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);
  
  pinMode(BUTTON_PIN, INPUT_PULLUP);

  // Initialize I2C and OLED
#if defined(ARDUINO_ARCH_ESP32)
  Wire.begin(SDA_PIN, SCL_PIN);
#else
  Wire.begin();
#endif

  if(!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println(F("OLED SSD1306 allocation failed. Continuing without OLED..."));
  } else {
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(10, 10);
    display.println("Smart Grapevine");
    display.setCursor(10, 25);
    display.println("Monitoring System");
    display.setCursor(10, 45);
    display.println("Booting up...");
    display.display();
    delay(2000);
  }
  
  // Boot notification beep
  triggerBuzzerPattern(1);
  updateOLED();
}

void loop() {
  // 1. READ MANUAL OVERRIDE BUTTON
  bool buttonReading = digitalRead(BUTTON_PIN);
  
  if (buttonReading != lastButtonState) {
    lastDebounceTime = millis();
  }
  
  if ((millis() - lastDebounceTime) > debounceDelay) {
    if (buttonReading == LOW && lastButtonState == HIGH) {
      // Cycle through modes
      int nextMode = (int)currentMode + 1;
      if (nextMode > (int)MODE_MANUAL_ALL_ON) {
        nextMode = (int)MODE_AI;
      }
      currentMode = (SystemMode)nextMode;
      
      // Perform actions based on new mode
      if (currentMode == MODE_AI) {
        setAllRelays(false, false, false, false);
        currentClass = "STANDBY";
        currentConfidence = 0.0;
        triggerBuzzerPattern(1);
      } else {
        switch (currentMode) {
          case MODE_MANUAL_R1: setAllRelays(true, false, false, false); break;
          case MODE_MANUAL_R2: setAllRelays(false, true, false, false); break;
          case MODE_MANUAL_R3: setAllRelays(false, false, true, false); break;
          case MODE_MANUAL_R4: setAllRelays(false, false, false, true); break;
          case MODE_MANUAL_OFF: setAllRelays(false, false, false, false); break;
          case MODE_MANUAL_ALL_ON: setAllRelays(true, true, true, true); break;
        }
        triggerBuzzerPattern(1);
      }
      
      updateOLED();
      sendTelemetry();
    }
  }
  lastButtonState = buttonReading;

  // 2. READ SERIAL COMMANDS (Only apply if in AI Mode)
  if (Serial.available() > 0) {
    String serialData = Serial.readStringUntil('\n');
    serialData.trim();
    
    if (serialData.length() > 0) {
      // Expecting format: CMD_CHAR;CLASS_NAME;CONFIDENCE
      // Examples:
      // "0;Black Rot;0.92"
      // "2;Healthy;0.98"
      // "S;STANDBY;0.00"
      
      int firstSemi = serialData.indexOf(';');
      if (firstSemi != -1) {
        char cmd = serialData.charAt(0);
        int secondSemi = serialData.indexOf(';', firstSemi + 1);
        
        if (secondSemi != -1) {
          String className = serialData.substring(firstSemi + 1, secondSemi);
          String confStr = serialData.substring(secondSemi + 1);
          float conf = confStr.toFloat();
          
          if (currentMode == MODE_AI) {
            currentClass = className;
            currentConfidence = conf;
            
            switch (cmd) {
              case '0': // Black Rot
                setAllRelays(true, false, false, false);
                updateOLED();
                triggerBuzzerPattern(2);
                break;
              case '1': // ESCA
                setAllRelays(false, true, false, false);
                updateOLED();
                triggerBuzzerPattern(3);
                break;
              case '2': // Healthy
                setAllRelays(false, false, true, false);
                updateOLED();
                triggerBuzzerPattern(1);
                break;
              case '3': // Leaf Blight
                setAllRelays(false, false, false, true);
                updateOLED();
                triggerBuzzerPattern(4);
                break;
              case 'S': // Standby
              default:
                setAllRelays(false, false, false, false);
                updateOLED();
                break;
            }
            sendTelemetry();
          }
        }
      } else if (serialData.length() == 1) {
        // Fallback for single character control
        char cmd = serialData.charAt(0);
        if (currentMode == MODE_AI) {
          switch (cmd) {
            case '0':
              setAllRelays(true, false, false, false);
              currentClass = "Black Rot";
              currentConfidence = 1.0;
              updateOLED();
              triggerBuzzerPattern(2);
              break;
            case '1':
              setAllRelays(false, true, false, false);
              currentClass = "ESCA";
              currentConfidence = 1.0;
              updateOLED();
              triggerBuzzerPattern(3);
              break;
            case '2':
              setAllRelays(false, false, true, false);
              currentClass = "Healthy";
              currentConfidence = 1.0;
              updateOLED();
              triggerBuzzerPattern(1);
              break;
            case '3':
              setAllRelays(false, false, false, true);
              currentClass = "Leaf Blight";
              currentConfidence = 1.0;
              updateOLED();
              triggerBuzzerPattern(4);
              break;
            case 'S':
              setAllRelays(false, false, false, false);
              currentClass = "STANDBY";
              currentConfidence = 0.0;
              updateOLED();
              break;
          }
          sendTelemetry();
        }
      }
    }
  }
}
