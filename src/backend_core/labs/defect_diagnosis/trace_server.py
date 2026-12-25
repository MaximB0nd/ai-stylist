"""Observe the unmodified handler on real HTTP without logging input contents."""

import math
import sys

import uvicorn


def trace(frame, event, arg):
    filename = frame.f_code.co_filename.replace("\\", "/")
    function = frame.f_code.co_name
    handler = filename.endswith("/app/main.py") and function == "validation_exception_handler"
    render = filename.endswith("/starlette/responses.py") and function == "render"
    if handler and event == "call":
        errors = frame.f_locals["exc"].errors()
        for error in errors:
            value = error.get("input")
            print(f"TRACE {filename}:{frame.f_lineno} {function} "
                  f"type={error['type']} loc={error['loc']} "
                  f"input_type={type(value).__name__} "
                  f"nonfinite={isinstance(value, float) and not math.isfinite(value)}", flush=True)
    elif render and event == "call" and frame.f_locals["self"].status_code == 422:
        print(f"TRACE {filename}:{frame.f_lineno} JSONResponse.render expected_status=422", flush=True)
    elif render and event == "exception" and isinstance(arg[1], ValueError):
        print(f"TRACE {filename}:{frame.f_lineno} JSONResponse.render "
              f"exception={arg[0].__name__}: {arg[1]}", flush=True)
    return trace


if __name__ == "__main__":
    sys.settrace(trace)
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, log_level="info")
