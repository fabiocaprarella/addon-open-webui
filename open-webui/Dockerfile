ARG BUILD_FROM
FROM ${BUILD_FROM}

COPY run.sh healthcheck.sh /
RUN chmod a+x /run.sh /healthcheck.sh

# Upstream checks plain HTTP. This add-on may serve direct HTTPS through
# Uvicorn, so use a healthcheck that follows the configured scheme and port.
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD ["/healthcheck.sh"]

CMD [ "/run.sh" ]
