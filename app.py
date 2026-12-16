from flask import Flask, render_template, request, redirect, url_for, abort
from gpiozero import PWMLED
import RPi.GPIO as GPIO
import threading
import math
from time import monotonic
from enum import Enum


class Mode(Enum):
    FIXED = 0
    FADE = 1
    SHOW = 2
    MORSE = 3


# Modes as shown in the web page: route name, label and short description
MODES = [
    {'key': 'fixed', 'mode': Mode.FIXED, 'label': 'Fisse', 'desc': 'sempre accese'},
    {'key': 'fade', 'mode': Mode.FADE, 'label': 'Fade', 'desc': 'si accendono piano'},
    {'key': 'show', 'mode': Mode.SHOW, 'label': 'Show', 'desc': 'lampi e sfumature'},
    {'key': 'morse', 'mode': Mode.MORSE, 'label': 'Morse', 'desc': 'messaggio in codice'},
]
MODES_BY_KEY = {m['key']: m['mode'] for m in MODES}

morse_dict = {
    'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.',
                    'G': '--.', 'H': '....', 'I': '..', 'J': '.---', 'K': '-.-', 'L': '.-..',
                    'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.',
                    'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-',
                    'Y': '-.--', 'Z': '--..', ' ': '/'
}
morse_code = "MERRY CHRISTMAS"


# Set whenever a mode changes, to wake up the thread that drives the lights
mode_changed = threading.Event()


class LedChannel:
    """One string of lights on its own GPIO pin, with its own mode.

    Each effect is a generator: it sets the light and yields how many seconds
    to wait before its next step. A single thread (control_leds) runs the
    effects of every channel, so the GPIO pins are never driven from two
    threads at once.
    """

    def __init__(self, pin, name):
        self.pin = pin
        self.name = name
        self.mode = Mode.FIXED
        self.led = PWMLED(pin, active_high=True, initial_value=0, frequency=50)
        self._restart = True
        self._effect = None
        self._next_step = 0.0

    def set_mode(self, mode):
        # The running effect stops and the new one starts from the beginning,
        # so channels switched together also stay in step with each other.
        self.mode = mode
        self._restart = True
        mode_changed.set()

    def close(self):
        self.led.close()

    def step(self, now):
        """Run the effect up to `now` and return the time of its next step."""
        if self._restart:
            self._restart = False
            self._effect = self._new_effect()
            self._next_step = now
        while self._next_step <= now:
            try:
                self._next_step += next(self._effect)
            except StopIteration:
                self._effect = self._new_effect()  # the effect loops forever
        return self._next_step

    def _new_effect(self):
        effects = {
            Mode.FIXED: self._fixed,
            Mode.FADE: self._fade,
            Mode.SHOW: self._show,
            Mode.MORSE: self._morse,
        }
        return effects[self.mode]()

    def _fixed(self):
        self.led.value = 1
        yield math.inf  # stay on until the mode changes

    def _fade(self):
        for val in range(1, 11):
            self.led.value = val * 0.1
            yield 0.3
        yield 1
        for val in range(0, 10):
            self.led.value = 1 - (val * 0.1)
            yield 0.3
        yield 1

    def _show(self):
        self.led.value = 1
        yield 0.8
        self.led.value = 0
        yield 0.8
        for _ in range(0, 10):
            self.led.value = 1
            yield 0.2
            self.led.value = 0
            yield 0.2
        yield from self._fade()

    def _morse(self):
        for char in morse_code:
            if char in morse_dict:
                for symbol in morse_dict[char]:
                    if symbol == '.':
                        self.led.value = 1
                        yield 0.2
                    elif symbol == '-':
                        self.led.value = 1
                        yield 0.6
                    elif symbol == '/':
                        yield 1.4  # Space between words
                    self.led.value = 0
                    yield 0.2
                yield 0.6  # Space between letters


def control_leds():
    """The only thread that touches the GPIO pins: runs every channel's effect."""
    while True:
        mode_changed.clear()
        next_step = min(channel.step(monotonic()) for channel in channels.values())
        if next_step == math.inf:
            mode_changed.wait()
        else:
            mode_changed.wait(max(0, next_step - monotonic()))


# Led config
GPIO.setmode(GPIO.BCM)
ledPin = 21
ledPin2 = 12
channels = {
    'ch1': LedChannel(ledPin, 'Luci 1'),
    'ch2': LedChannel(ledPin2, 'Luci 2'),
}

# True: every command goes to all the channels together
linked = True

app = Flask(__name__)


def shutdown_server():
    func = request.environ.get('werkzeug.server.shutdown')
    if func is None:
        raise RuntimeError('Not running with the Werkzeug Server')
    func()


@app.route('/shutdown', methods=['POST'])
def shutdown():
    shutdown_server()
    return 'Server shutting down...'


@app.route('/')
def index():
    return render_template('index.html', channels=channels, linked=linked, modes=MODES)


@app.route('/link', methods=['POST'])
def link():
    global linked
    linked = request.form.get('linked') == 'on'
    if linked:
        # Back to joint control: every channel follows the first one, in step
        mode = channels['ch1'].mode
        for channel in channels.values():
            channel.set_mode(mode)
    return redirect(url_for('index'))


@app.route('/toggle_<key>', methods=['POST'])
def toggle(key):
    mode = MODES_BY_KEY.get(key)
    if mode is None:
        abort(404)
    # Without a target (e.g. curl -X POST .../toggle_fade) all channels change
    target = request.form.get('target', 'all')
    if linked or target == 'all':
        targets = channels.values()
    elif target in channels:
        targets = [channels[target]]
    else:
        abort(400)
    for channel in targets:
        channel.set_mode(mode)
    return redirect(url_for('index'))


# Separate thread to control the lights
led_thread = threading.Thread(target=control_leds, daemon=True)
led_thread.start()

if __name__ == "__main__":
    try:
        app.run(host='0.0.0.0', port=5000, debug=False)
    finally:
        for channel in channels.values():
            channel.close()
