FROM stylist-backend-release:1.0.1
USER root
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev nasm gdb binutils git && rm -rf /var/lib/apt/lists/*
WORKDIR /work
ENV PYTHONPATH=/work/src/backend_core
ENTRYPOINT ["python", "src/backend_core/labs/debug_execution/run_linux.py"]
