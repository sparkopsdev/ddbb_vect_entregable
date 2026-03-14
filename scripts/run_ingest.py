from app.services.ingest_service import IngestService


if __name__ == '__main__':
    service = IngestService()
    print(service.run())
