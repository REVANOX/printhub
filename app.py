from printhub import create_app
from printhub.printers import register_cups_printer
from printhub.storage import load_printers

app = create_app()

__all__ = ["app", "create_app", "load_printers", "register_cups_printer"]

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8095, threaded=True)
