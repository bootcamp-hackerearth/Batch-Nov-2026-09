import hashlib
#This is a library used to to generate a hashvalue
from loyalty import create_app
from loyalty.extensions import db
from loyalty.models.member import Member
from sqlalchemy.exc import SQLAlchemyError


app = create_app()
#This function creates a instance for the flask application

with app.app_context(): #

    # Sample member details
    mobile = "9000000001"
    email = "demo@example.com"

    # Convert mobile and email into hashes
    mobile_hash = hashlib.sha256( 
        mobile.encode()#This is used to convert the python string to byte code
    ).hexdigest()

    email_hash = hashlib.sha256(
        email.encode()
    ).hexdigest()

    try:

        # Check whether the member already exists
        existing_member = Member.query.filter_by( #This search the member table in wether the number already exists
            mobile_hash=mobile_hash
        ).first() #returns first record that matches the query

        if existing_member:

            print("Member already exists")
            member = existing_member

        else:

            # Create a new Member object
            member = Member(
                mobile_hash=mobile_hash,
                email_hash=email_hash
            )

            # Add the member to the database session
            db.session.add(member) 

            # Permanently save the member
            db.session.commit()
#member() creates the python object add() converts the object in to data base session and commit store the data in the mysql database
            print("Member registered successfully")

        # Display member details
        print("Member ID:", member.member_id)
        print("Membership Tier:", member.tier)
        print("Created At:", member.created_at)

    except SQLAlchemyError as error:
#This is used  to handle the error that occurs during the data base operation
        # Cancel the failed transaction
        db.session.rollback()

        print("Database operation failed:", error)