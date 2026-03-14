from app.vectorstore.weaviate_store import WeaviateStore


if __name__ == '__main__':
    store = WeaviateStore()
    store.ensure_collection()
    print('Collection ready')
