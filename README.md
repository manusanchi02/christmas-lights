# 🎄 Christmas Lights Controller

A Raspberry Pi project to control Christmas lights via a web interface with multiple lighting modes.

![Circuit Scheme](docs/scheme.png)

## 📋 Description

This project allows you to control Christmas lights through a Raspberry Pi using a simple web interface. It drives two independent strings of lights (on GPIO 21 and GPIO 12), and offers different lighting modes that can be selected from any device connected to the same network as the Raspberry Pi.

### Main Features

- **Web Control**: Responsive web interface accessible from smartphones, tablets, or computers
- **Two Light Strings**: Control both strings together, or each one separately with its own mode
- **Multiple Modes**: Various lighting modes to create festive atmospheres
- **PWM Control**: Precise brightness control through PWM modulation
- **Multi-threading**: The web server and the lights run in parallel; a mode change takes effect immediately
- **Remote Shutdown**: Ability to shut down the system from the web interface

## 🎨 Available Modes

### 🔆 Fixed
Lights remain on at constant maximum intensity.

### 🌊 Fade
Gradual fade effect: lights slowly increase in intensity to maximum, then decrease until they turn off, creating a continuous "breathing" cycle.

### ✨ Show
A complex sequence that combines different effects:
- Initial flash
- Rapid sequence of on/off switching
- Gradual fade in and fade out

### 📡 Morse
Lights transmit the message "MERRY CHRISTMAS" in Morse code, using:
- Dots (short signals) of 0.2 seconds
- Dashes (long signals) of 0.6 seconds
- Pauses between letters and words according to Morse standard

## 🔧 Required Hardware

- Raspberry Pi (any model with GPIO)
- Christmas lights or LED strip
- Appropriate resistors
- Power supply for the lights (if needed)
- Connecting wires
- Transistor or LED driver (e.g., MOSFET) - only if required by your specific lights

### Circuit Scheme

The complete circuit is available in the `docs/` folder both in Fritzing format (`.fzz`) and as a PNG image. 

**Important Notes:**
- The scheme shows the first string of lights on **GPIO 21**. The second string is wired the same way on **GPIO 12**.
- Both pins are driven with PWM through gpiozero. GPIO 12 is also one of the Raspberry Pi hardware PWM pins (12, 13, 18, 19).
- The **resistor value** shown in the schematic is arbitrary and must be calculated based on the actual lights you connect.
- The **red LED** in the diagram is just a placeholder. In the actual implementation, this should be replaced with your real Christmas lights (connected through an appropriate driver/transistor).

## 💻 Technologies Used

- **Python**: Main project language
- **Flask**: Web framework for the user interface
- **gpiozero**: Library for Raspberry Pi GPIO control
- **Bootstrap 5**: CSS framework for responsive interface
- **Threading**: A single thread drives every string of lights, in parallel with the web server

## 🚀 Installation

### Prerequisites

```bash
# Update the system
sudo apt update && sudo apt upgrade -y

# Install Python and pip if not already present
sudo apt install python3 python3-pip -y
```

### Install Dependencies

```bash
# Install required Python libraries
pip3 install flask gpiozero
```

### Setup

1. Clone the repository:
```bash
git clone https://github.com/manusanchi02/christmas-lights.git
cd christmas-lights
```

2. Make sure your lights are correctly connected to GPIO 21 and GPIO 12 through an appropriate driver circuit

## 📱 Usage

### Starting the Application

```bash
python3 app.py
```

The application will be accessible from:
- Local: `http://localhost:5000`
- From other devices: `http://[RASPBERRY-PI-IP]:5000`

### Web Interface

The interface features:
- A **"Controlla insieme"** switch:
  - **on**: a single panel whose buttons set the mode of both strings, which run in step
  - **off**: the page splits in two halves, one panel per string ("Luci 1" on GPIO 21, "Luci 2" on GPIO 12), each with its own mode
  - switching it back on makes "Luci 2" follow the mode of "Luci 1"
- Four buttons per panel to select the mode (Fisse, Fade, Show, Morse), with the active one highlighted
- A small light next to each panel that mimics the current mode
- Shutdown button to power off the system

The switch state is kept on the Raspberry Pi, so it stays the same after a reload or from another device.

### iOS Shortcut for Quick Launch

For iOS users, you can create a Siri shortcut to start the application remotely via SSH:

1. Open the **Shortcuts** app on your iOS device
2. Tap **+** to create a new shortcut
3. Add the **"Run Script Over SSH"** action
4. Configure the SSH connection:
   - **Host**: Your Raspberry Pi's IP address
   - **Port**: 22 (default SSH port)
   - **User**: Your Raspberry Pi username (usually `pi`)
   - **Authentication**: Use password or SSH key
5. In the **Script** field, enter the command to start the application:
   ```bash
   cd ~/christmas-lights && python3 app.py
   ```
   Or use the full path if located elsewhere:
   ```bash
   cd /path/to/christmas-lights && python3 app.py
   ```
6. Name your shortcut (e.g., "Start Christmas Lights")
7. Optionally, add it to your home screen or use with Siri voice commands

**Tip**: You can create separate shortcuts for different modes by using curl commands to directly trigger specific endpoints:
```bash
# Both strings of lights
curl -X POST http://[RASPBERRY-PI-IP]:5000/toggle_fade

# Only one string (works when "Controlla insieme" is off): target=ch1 (GPIO 21) or target=ch2 (GPIO 12)
curl -X POST -d target=ch2 http://[RASPBERRY-PI-IP]:5000/toggle_morse
```

Available endpoints: `toggle_fixed`, `toggle_fade`, `toggle_show`, `toggle_morse`. To turn the "Controlla insieme" switch on or off:
```bash
curl -X POST -d linked=on http://[RASPBERRY-PI-IP]:5000/link   # on
curl -X POST http://[RASPBERRY-PI-IP]:5000/link                # off
```

## 🛠️ Advanced Configuration

### Changing GPIO Pins

In the `app.py` file, modify the variables:
```python
ledPin = 21   # First string of lights ("Luci 1")
ledPin2 = 12  # Second string of lights ("Luci 2")
```

The strings themselves are listed in the `channels` dictionary right below, where you can also rename them or add more.

**⚠️ Warning**: Raspberry Pi hardware PWM pins are GPIO 12, 13, 18, and 19. Other pins may give flickering or poor performance. See [GPIO scheme](https://pinout.xyz/#)

### Customizing Effects

Each lighting effect is a method of the `LedChannel` class in `app.py` (`_fixed`, `_fade`, `_show`, `_morse`). You can modify:
- Transition speeds: each effect `yield`s how many seconds to wait before its next step (never call `sleep()` there: it would stop every string of lights)
- Maximum/minimum intensity (`self.led.value`)
- On/off sequences

### Custom Morse Message

Modify the string in `app.py`:
```python
morse_code = "MERRY CHRISTMAS"  # Customize your message
```

## 📁 Project Structure

```
christmas-lights/
├── app.py                 # Main Flask application
├── templates/
│   └── index.html        # Web interface
├── static/
│   └── style.css         # CSS styles
├── docs/
│   ├── scheme.fzz        # Fritzing scheme
│   └── scheme.png        # Circuit scheme image
├── LICENSE
└── README.md
```

## 🔒 Security

- The application is configured to accept connections from any IP address on the local network (`host='0.0.0.0'`)
- Debug mode is disabled for security reasons
- It is recommended to use the application only on trusted networks

## 📝 License

This project is released under the license specified in the LICENSE file.

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!

## 👤 Author

**manusanchi02**

- GitHub: [@manusanchi02](https://github.com/manusanchi02)

## 🎅 Happy Holidays!

Enjoy your Raspberry Pi-controlled Christmas lights! 🎄✨
