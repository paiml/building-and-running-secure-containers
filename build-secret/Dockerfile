FROM python:3.13.18-slim-trixie
COPY uses_token.py /
RUN --mount=type=secret,id=build_token,env=BUILD_TOKEN python /uses_token.py
