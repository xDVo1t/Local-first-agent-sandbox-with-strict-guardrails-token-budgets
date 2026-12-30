FROM python:3.12-slim


RUN groupadd -r sandbox && useradd -r -g sandbox -d /workspace -s /sbin/nologin sandbox

# Pre-install standard data analysis libraries so containers need zero internet access
RUN pip install --no-cache-dir \
    numpy==2.2.1 \
    pandas==2.2.3 \
    scipy==1.14.1 \
    matplotlib==3.10.0

WORKDIR /workspace
RUN chown -R sandbox:sandbox /workspace

USER sandbox