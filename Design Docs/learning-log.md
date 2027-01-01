# What Do the client fixtures do and why should each test start with an empty database?
What I understand that the client fixture does is create the database engine
and we can use it to establish a local database session so we don't mess with any of the 
real data that is being processed. The reason that this is important because we don't
want to fill our database with fake data taking up space and compute power on our database when it doesn't need to be. Another reason is that we have a specific case that we want to test so having a database that is filled with another test case's data could cause confusion from remembering the tables that were edited already. 
For example I can repeat creating project app Chrome in a different test case from the test_basic_flow with the wrong settings to test it. 
# What does confest.py do before and after its yield?
Before the yield the engine is created with the arguments of url "sqlite:// and 
check same thread false to create a local database. In the client function
the it creates a TestingSession which is a sessionmaker variable from sqlalchemy.orm that is made for testing. The yield db waits til the db is done and ready to be closed then it always closes with the finally try and finally statement. After the finally
it seems like it overrides the database waits for the test client to turn off?
Then it clears the dependency ovverides and drops all metadata so the database is gone.

Another thing it could do is that the override_get_db does is create the testing sessions for each test method we have in test_api and once its done it closes and clears the data safetly. 