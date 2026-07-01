# Photobooth

Nikon D750 photobooth over USB: capture via digiCamControl, dither for thermal receipt printers, print via ESC/POS.

## Setup

```powershell
pip install -r requirements.txt
python main.py setup
```

Edit `config.toml` (copied from `config.example.toml`). Install [digiCamControl](https://digicamcontrol.com), connect the D750 in PTP mode, and enable the web server.

## Run

```powershell
python main.py run          # booth UI
python main.py process photo.jpg
```
