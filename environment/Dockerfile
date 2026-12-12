# Optional linux/amd64 build. Use the repository root as the context.
FROM continuumio/miniconda3:25.3.1-1 AS analysis
COPY environment/conda-linux-64.lock /tmp/analysis.lock
RUN conda create --yes --prefix /opt/analysis --file /tmp/analysis.lock

FROM python:3.14.7-slim-bookworm
WORKDIR /work
COPY --from=analysis /opt/analysis /opt/analysis
ENV PATH="/usr/local/bin:/opt/analysis/bin:${PATH}"
COPY environment/python.lock environment/
RUN python -m pip install --no-cache-dir -r environment/python.lock
COPY . .
RUN python -m pip install --no-build-isolation --no-deps .
ENV SILENTFAIL_REQUIRE_INTEGRATION=1
CMD ["python", "-m", "pytest", "-q", "tests", "integration"]
