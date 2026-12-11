📄 2. Update .env to match Docker settings
Ensure this is in your .env file:

bash
Copy
Edit
DATABASE_URL=postgresql://peerxchange_user:peerxchange_pass@localhost:5432/peerxchange
▶️ 3. Start PostgreSQL with Docker
In your project root:

bash
Copy
Edit
docker-compose up -d
This will:

Pull the latest postgres:15 image

Start PostgreSQL listening on localhost:5432

Persist your data in a named volume (pgdata)

🧪 4. Check if it's working
Run:

docker logs peerxchange_postgres

You should see something like:

pgsql

database system is ready to accept connections
Or test with:

docker exec -it peerxchange_postgres psql -U peerxchange_user -d peerxchange
🏁 5. Now run the setup script again
bash
Copy
Edit
python setup_database.py --setup-db
Or with the Makefile:

bash
Copy
Edit
make setup
🎯 Benefits of Docker for PostgreSQL
Feature Docker PostgreSQL Native Install
Easy setup & teardown ✅ ❌
Version control ✅ ❌
Cross-platform support ✅ ✅
Isolation from system ✅ ❌
