
# ============================================================
# PART 1: IMPORTING REQUIRED LIBRARIES
# ============================================================

import hashlib
# hashlib is a Python library used to generate hash values.
# We use SHA-256 to hash mobile numbers and email addresses.
# This helps us avoid storing the original values directly.

import re
# re stands for Regular Expression.
# It is used to check whether text follows a particular pattern.
# Example: Checking whether a mobile number has exactly 10 digits.

from flask import Blueprint, request, jsonify, current_app
# Blueprint   -> Organises related API routes into separate modules.
# request     -> Reads information sent by Postman.
# jsonify     -> Converts Python data into a JSON HTTP response.
# current_app -> Gives access to the currently running Flask application.
#               We use it to record errors in application logs.

from sqlalchemy import select
# select() is used to construct database SELECT queries.
# Example: Searching for a member using their mobile hash.

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
# IntegrityError -> Occurs when a database constraint is violated.
#                   Example: Trying to insert a duplicate mobile hash.
#
# SQLAlchemyError -> Handles other SQLAlchemy database-related errors.

from loyalty.extensions import db
# Imports the db object from extensions.py.
# This object helps Python communicate with MySQL through SQLAlchemy.
# We use db.session to perform database operations.

from loyalty.models.member import Member
# Imports the Member class from models/member.py.
# Member is our database model representing the member table.
# We use this class to create and retrieve member records.


# ============================================================
# PART 2: CREATING THE MEMBER BLUEPRINT
# ============================================================

members_bp = Blueprint(
    "members",
    # "members" is the name of our Blueprint.
    # Flask uses this name to identify the Blueprint.

    __name__,
    # __name__ identifies the current Python module.
    # Here, it refers to the members.py module.

    url_prefix="/api/v1/loyalty/members"
    # This is the common URL prefix for all member APIs.
    #
    # For example:
    # POST -> /api/v1/loyalty/members
    # GET  -> /api/v1/loyalty/members/<member_id>
    #
    # We do not need to repeat this entire prefix
    # in every route.
)


# ============================================================
# PART 3: HASHING FUNCTION
# ============================================================

def hash_value(value):
    # This function accepts a string as input.
    # Example: "9876500001"

    return hashlib.sha256(
        value.encode("utf-8")
        # encode("utf-8") converts the string into bytes.
        # SHA-256 requires bytes as its input.
    ).hexdigest()
    # hexdigest() converts the generated hash into
    # a readable hexadecimal string.
    #
    # SHA-256 produces a 64-character hexadecimal hash.
    #
    # This function is reusable for both mobile and email.


# ============================================================
# PART 4: VALIDATING AND NORMALIZING MEMBER DATA
# ============================================================

def validate_member_payload(data):
    # This function checks whether the information sent
    # by the customer is valid before registration.
    #
    # It performs:
    # 1. JSON object validation.
    # 2. Mobile number validation.
    # 3. Email validation.
    # 4. Data normalization.
    #
    # IMPORTANT:
    # This function only validates data.
    # It does NOT save anything into MySQL.


    # --------------------------------------------------------
    # STEP 4.1: CHECK WHETHER THE REQUEST IS A JSON OBJECT
    # --------------------------------------------------------

    if not isinstance(data, dict):
        # isinstance() checks the datatype of a value.
        #
        # dict means Python dictionary.
        #
        # When Postman sends a JSON object, Flask converts it
        # into a Python dictionary.
        #
        # Example:
        # {
        #     "mobile": "9876500001",
        #     "email": "student@example.com"
        # }
        #
        # If someone sends "hello" instead of a JSON object,
        # this condition becomes True.

        return None, "Request body must be a JSON object"
        # None means no valid data was produced.
        # The second value contains the error message.
        #
        # Our function returns TWO values:
        # (validated_data, error)


    # --------------------------------------------------------
    # STEP 4.2: EXTRACT MOBILE NUMBER AND EMAIL
    # --------------------------------------------------------

    mobile = data.get("mobile")
    # .get("mobile") retrieves the mobile value
    # using the dictionary key "mobile".
    #
    # If the mobile key is missing, it returns None.

    email = data.get("email")
    # Retrieves the email value.
    # Email is optional in our project.


    # --------------------------------------------------------
    # STEP 4.3: CHECK WHETHER MOBILE NUMBER IS PROVIDED
    # --------------------------------------------------------

    if not isinstance(mobile, str):
        # Mobile number is mandatory.
        # It must be provided as a string.
        #
        # We use string because mobile numbers are identifiers,
        # not values used for mathematical calculations.

        return None, "Mobile number is required"


    # --------------------------------------------------------
    # STEP 4.4: REMOVE UNWANTED SPACES
    # --------------------------------------------------------

    mobile = mobile.strip()
    # strip() removes spaces at the beginning and end.
    #
    # Example:
    # " 9876500001 " becomes "9876500001"
    #
    # This cleans the user's input before validation.


    # --------------------------------------------------------
    # STEP 4.5: REMOVE OPTIONAL INDIAN COUNTRY CODE
    # --------------------------------------------------------

    if mobile.startswith("+91"):
        # startswith("+91") checks whether the mobile
        # number begins with the Indian country code.
        #
        # Example:
        # "+919876500001" starts with "+91".

        mobile = mobile[3:].strip()
        # [3:] takes the string starting from index 3.
        #
        # Example:
        # "+919876500001"[3:] becomes "9876500001".
        #
        # We remove +91 because our validation expects
        # a 10-digit Indian mobile number.


    # --------------------------------------------------------
    # STEP 4.6: VALIDATE THE INDIAN MOBILE NUMBER
    # --------------------------------------------------------

    if not re.fullmatch(r"[6-9][0-9]{9}", mobile):
        # re.fullmatch() checks whether the ENTIRE string
        # follows the specified pattern.
        #
        # Pattern: r"[6-9][0-9]{9}"
        #
        # [6-9]    -> First digit must be 6, 7, 8 or 9.
        # [0-9]    -> A digit from 0 to 9.
        # {9}      -> Exactly nine additional digits.
        #
        # Total = 1 + 9 = 10 digits.
        #
        # Examples:
        # 9876500001 -> Valid format.
        # 8765400001 -> Valid format.
        # 12345      -> Invalid.
        # 5678901234 -> Invalid.

        return None, "Enter a valid 10-digit mobile number"


    # --------------------------------------------------------
    # STEP 4.7: VALIDATE OPTIONAL EMAIL
    # --------------------------------------------------------

    if email is not None:
        # Email is optional.
        # If the customer provides an email,
        # we need to validate it.
        #
        # If email is None, we skip this entire block.

        if not isinstance(email, str):
            # Email must be a string.

            return None, "Email must be a string"


        email = email.strip().lower()
        # strip() removes unwanted spaces.
        # lower() converts the email into lowercase.
        #
        # Example:
        # " STUDENT@GMAIL.COM "
        # becomes "student@gmail.com".


        if len(email) > 254 or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        ):
            # len(email) counts the characters.
            # Email longer than 254 characters is rejected.
            #
            # Regular expression explanation:
            #
            # [^@\s]+ -> One or more characters other than
            #            @ and whitespace.
            #
            # @       -> Email must contain @.
            #
            # [^@\s]+ -> Characters after @.
            #
            # \.      -> Email must contain a dot.
            #
            # [^@\s]+ -> Characters after the dot.
            #
            # fullmatch() checks the entire email.
            #
            # Examples:
            # student@gmail.com -> Valid format.
            # invalidemail      -> Invalid.
            # student@gmail     -> Invalid.

            return None, "Enter a valid email address"


    # --------------------------------------------------------
    # STEP 4.8: RETURN CLEANED AND VALIDATED DATA
    # --------------------------------------------------------

    return {
        "mobile": mobile,
        "email": email
    }, None

    # We return TWO values:
    #
    # First value:
    # Dictionary containing validated mobile and email.
    #
    # Second value:
    # None means no validation error occurred.
    #
    # IMPORTANT:
    # We have only validated the information.
    # Database insertion happens later in register_member().


# ============================================================
# PART 5: POST API - REGISTER A NEW MEMBER
# ============================================================

@members_bp.post("")
# This decorator connects an HTTP POST request
# to the register_member() function.
#
# Blueprint prefix:
# /api/v1/loyalty/members
#
# Route path:
# ""
#
# Complete endpoint:
# POST /api/v1/loyalty/members


def register_member():

    # --------------------------------------------------------
    # STEP 5.1: READ THE JSON REQUEST FROM POSTMAN
    # --------------------------------------------------------

    data = request.get_json(silent=True)
    # request.get_json() reads the incoming JSON request.
    #
    # Example Postman body:
    #
    # {
    #     "mobile": "9876500001",
    #     "email": "student@example.com"
    # }
    #
    # Flask converts the JSON object into a Python dictionary.
    #
    # silent=True means invalid JSON is handled without
    # raising the usual JSON parsing exception.
    # In that situation, Flask returns None.


    # --------------------------------------------------------
    # STEP 5.2: CALL THE VALIDATION FUNCTION
    # --------------------------------------------------------

    validated_data, error = validate_member_payload(data)
    # We call the function defined above.
    #
    # It checks the mobile and email.
    #
    # It returns TWO values:
    #
    # validated_data -> Cleaned and valid information.
    # error          -> Error message, if any.
    #
    # Example of successful output:
    #
    # validated_data = {
    #     "mobile": "9876500001",
    #     "email": "student@example.com"
    # }
    #
    # error = None


    # --------------------------------------------------------
    # STEP 5.3: HANDLE VALIDATION ERRORS
    # --------------------------------------------------------

    if error:
        # If an error message exists,
        # the condition becomes True.
        #
        # We stop registration here.
        # Invalid information must not reach MySQL.

        return jsonify({
            "error": {
                "code": "VALIDATION_ERROR",
                "message": error
            }
        }), 400

        # jsonify() converts Python data into JSON.
        #
        # 400 means Bad Request.
        #
        # Example:
        # Invalid mobile number.
        #
        # The function returns immediately.
        # The remaining registration code will not execute.


    # --------------------------------------------------------
    # STEP 5.4: HASH THE MOBILE NUMBER
    # --------------------------------------------------------

    mobile_hash = hash_value(
        validated_data["mobile"]
    )
    # We call our hash_value() function.
    #
    # It takes the validated mobile number.
    # It generates its SHA-256 hash.
    #
    # The hash is stored in mobile_hash.
    #
    # We use this value for duplicate checking
    # and database storage.


    # --------------------------------------------------------
    # STEP 5.5: HASH THE EMAIL IF PROVIDED
    # --------------------------------------------------------

    email_hash = (
        hash_value(validated_data["email"])
        if validated_data["email"] is not None
        else None
    )

    # This is a conditional expression (ternary expression).
    #
    # Meaning:
    # If email exists -> Generate its hash.
    # If email is None -> Store None.
    #
    # Email is optional in our project.
    #
    # Equivalent normal if-else:
    #
    # if validated_data["email"] is not None:
    #     email_hash = hash_value(validated_data["email"])
    # else:
    #     email_hash = None


    # --------------------------------------------------------
    # STEP 5.6: START DATABASE ERROR HANDLING
    # --------------------------------------------------------

    try:
        # We place database operations inside try.
        #
        # If a database error occurs,
        # the corresponding except block handles it.
        #
        # This prevents unexpected database errors
        # from crashing the application.


        # ----------------------------------------------------
        # STEP 5.7: CHECK WHETHER MEMBER ALREADY EXISTS
        # ----------------------------------------------------

        existing_member = db.session.scalar(
            select(Member).where(
                Member.mobile_hash == mobile_hash
            )
        )

        # select(Member):
        # Creates a query to retrieve Member records.
        #
        # .where():
        # Adds a condition to the query.
        #
        # Member.mobile_hash == mobile_hash:
        # Searches for a member whose stored mobile hash
        # matches the hash of the incoming mobile number.
        #
        # db.session.scalar():
        # Executes the query and returns the first matching
        # scalar result, or None if no member is found.
        #
        # Similar SQL:
        #
        # SELECT *
        # FROM member
        # WHERE mobile_hash = 'generated_hash';
        #
        # Result:
        # Existing Member object -> If found.
        # None                   -> If not found.


        # ----------------------------------------------------
        # STEP 5.8: REJECT DUPLICATE REGISTRATION
        # ----------------------------------------------------

        if existing_member is not None:
            # If a matching member is found,
            # we should not register the same mobile again.

            return jsonify({
                "error": {
                    "code": "MEMBER_ALREADY_EXISTS",
                    "message": "Member already registered"
                }
            }), 409

            # 409 means Conflict.
            #
            # The registration conflicts with an existing record.
            #
            # return stops the function immediately.
            # No new member is created.


        # ----------------------------------------------------
        # STEP 5.9: CREATE A NEW MEMBER OBJECT
        # ----------------------------------------------------

        member = Member(
            mobile_hash=mobile_hash,
            email_hash=email_hash
        )

        # Member is the model imported from member.py.
        #
        # We create a new Python object using that model.
        #
        # We pass:
        # mobile_hash -> Hashed mobile number.
        # email_hash  -> Hashed email or None.
        #
        # Other fields such as member_id, tier and created_at
        # must be generated through model defaults,
        # database defaults or other model logic.


        # ----------------------------------------------------
        # STEP 5.10: ADD THE MEMBER TO THE DATABASE SESSION
        # ----------------------------------------------------

        db.session.add(member)

        # This tells SQLAlchemy that we want to insert
        # the new Member object into the database.
        #
        # At this stage, the transaction is not committed.
        #
        # Think of this as preparing the record for saving.


        # ----------------------------------------------------
        # STEP 5.11: COMMIT THE TRANSACTION
        # ----------------------------------------------------

        db.session.commit()

        # commit() commits the current database transaction.
        #
        # SQLAlchemy sends the required INSERT operation
        # to MySQL and commits it.
        #
        # If successful, the new member record is saved.
        #
        # If it fails, an exception is raised and handled below.


        # ----------------------------------------------------
        # STEP 5.12: RETURN SUCCESSFUL RESPONSE
        # ----------------------------------------------------

        return jsonify({
            "message": "Member registered successfully",
            "member": member.to_dict()
        }), 201

        # member.to_dict():
        # Calls the to_dict() method defined in member.py.
        # It converts the Member object into a dictionary.
        #
        # jsonify():
        # Converts that dictionary into a JSON response.
        #
        # 201 means Created.
        #
        # It indicates that a new member was successfully
        # registered and the database transaction committed.


    # ========================================================
    # PART 6: HANDLING DATABASE ERRORS
    # ========================================================

    except IntegrityError as error:

        # IntegrityError occurs when a database constraint
        # is violated.
        #
        # Example:
        # A duplicate mobile hash is inserted.
        #
        # This can happen when two requests try to register
        # the same mobile number at almost the same time.


        # ----------------------------------------------------
        # STEP 6.1: ROLL BACK THE FAILED TRANSACTION
        # ----------------------------------------------------

        db.session.rollback()

        # rollback() cancels the failed transaction.
        #
        # It also allows the database session to be used
        # safely for subsequent operations.


        # ----------------------------------------------------
        # STEP 6.2: CHECK WHETHER IT IS A DUPLICATE ERROR
        # ----------------------------------------------------

        if (
            error.orig.args
            and error.orig.args[0] == 1062
            and "mobile_hash" in str(error.orig)
        ):

            # error.orig:
            # Original error returned by the database driver.
            #
            # 1062:
            # MySQL error code for a duplicate entry.
            #
            # "mobile_hash":
            # Checks whether the duplicate error relates
            # to the mobile_hash column.
            #
            # This helps identify concurrent duplicate
            # registration attempts.

            return jsonify({
                "error": {
                    "code": "MEMBER_ALREADY_EXISTS",
                    "message": "Member already registered"
                }
            }), 409

            # Return 409 Conflict for duplicate registration.


        # ----------------------------------------------------
        # STEP 6.3: LOG OTHER INTEGRITY ERRORS
        # ----------------------------------------------------

        current_app.logger.exception(
            "Member database constraint error"
        )

        # Records the detailed error in application logs.
        #
        # This helps developers investigate the problem.
        # We do not expose internal database details
        # to the customer.


        return jsonify({
            "error": {
                "code": "DATABASE_ERROR",
                "message": "Unable to register member"
            }
        }), 500

        # 500 means Internal Server Error.
        # A database-related operation failed.


    # --------------------------------------------------------
    # STEP 6.4: HANDLE OTHER SQLALCHEMY ERRORS
    # --------------------------------------------------------

    except SQLAlchemyError:

        db.session.rollback()
        # Undo the failed transaction.

        current_app.logger.exception(
            "Member registration failed"
        )
        # Record the error for developers.

        return jsonify({
            "error": {
                "code": "DATABASE_ERROR",
                "message": "Unable to register member"
            }
        }), 500

        # Return a safe JSON error response.
        # 500 means Internal Server Error.


# ============================================================
# PART 7: GET API - RETRIEVE MEMBER DETAILS
# ============================================================

@members_bp.get("/<uuid:member_id>")
# This decorator connects a GET request
# to the get_member() function.
#
# Complete URL:
# /api/v1/loyalty/members/<member_id>
#
# <uuid:member_id> means:
# The URL must contain a valid UUID.
#
# Example:
# /api/v1/loyalty/members/550e8400-e29b-41d4-a716-446655440000


def get_member(member_id):

    # This function retrieves an existing member
    # using the member ID provided in the URL.


    # --------------------------------------------------------
    # STEP 7.1: SEARCH FOR MEMBER USING PRIMARY KEY
    # --------------------------------------------------------

    member = db.session.get(
        Member,
        str(member_id)
    )

    # db.session.get() retrieves a database record
    # using its primary key.
    #
    # Member:
    # Tells SQLAlchemy which model/table to search.
    #
    # str(member_id):
    # Converts the UUID object received from Flask
    # into a string, matching our model's ID format
    # if the primary key is stored as a string.
    #
    # Similar SQL:
    #
    # SELECT *
    # FROM member
    # WHERE member_id = 'provided_uuid';
    #
    # If found:
    # member contains the Member object.
    #
    # If not found:
    # member becomes None.


    # --------------------------------------------------------
    # STEP 7.2: CHECK WHETHER MEMBER EXISTS
    # --------------------------------------------------------

    if member is None:

        return jsonify({
            "error": {
                "code": "MEMBER_NOT_FOUND",
                "message": "Member does not exist"
            }
        }), 404

        # If the member does not exist,
        # return a 404 Not Found response.
        #
        # 404 means the requested resource was not found.
        #
        # The function stops here.


    # --------------------------------------------------------
    # STEP 7.3: RETURN MEMBER INFORMATION
    # --------------------------------------------------------

    return jsonify({
        "member": member.to_dict()
    }), 200

    # member.to_dict():
    # Converts the Member model object into a dictionary.
    #
    # jsonify():
    # Converts the dictionary into JSON.
    #
    # 200 means OK.
    #
    # The member was successfully retrieved.
