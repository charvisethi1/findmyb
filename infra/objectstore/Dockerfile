# S3-compatible object storage (SeaweedFS). See docs/DECISIONS.md D-003.
FROM chrislusf/seaweedfs:4.57
COPY entrypoint.sh /findmyb-entrypoint.sh
EXPOSE 9000
ENTRYPOINT ["/findmyb-entrypoint.sh"]
