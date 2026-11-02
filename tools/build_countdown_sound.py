"""Reproducible draft countdown tone, pending the owner's listening approval."""
from pathlib import Path
import wave
from build_stopwatch_sounds import RATE, pcm

PATTERN = ((880, 160), (None, 90), (660, 160), (None, 90), (880, 300))


def main():
    target = Path(__file__).resolve().parents[1] / "addon/globalPlugins/awqati/sounds/timers/finished.wav"
    target.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(target), "wb") as stream:
        stream.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        stream.writeframes(pcm(PATTERN))


if __name__ == "__main__":
    main()
