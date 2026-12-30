# Public aggregate-only preview. Build from the studio/ directory.
FROM python:3.12-slim AS public_builder
WORKDIR /build
COPY build.py verify_public.py ./
COPY reports/model.json reports/energy.json reports/delivery.json reports/retention.json reports/retrieval.json reports/queue.json reports/
COPY examples/meter.csv examples/
COPY web/app.css web/meter.js web/analysis.js web/base.js web/overview.js web/site.js web/delivery.js web/energy.js web/cart.js web/split.js web/help.js web/
RUN python build.py --public && python verify_public.py Studio_Public.html

FROM python:3.12-slim
WORKDIR /site
COPY --from=public_builder /build/Studio_Public.html /site/index.html
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "http.server", "8000", "--bind", "0.0.0.0", "--directory", "/site"]
