#from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from dotenv import load_dotenv
load_dotenv()
#model=ChatGoogleGenerativeAI(model="gemini-3-flash-preview")
#llama-3.3-70b-versatile
model=ChatGroq(
    model="llama-3.1-8b-instant",
    temperature=0
)

#THE 3 WAY MATCH (PO VS GRN VS INVOICE)
from langchain_community.document_loaders import UnstructuredPDFLoader #loading the pdf to read the table
loader1=UnstructuredPDFLoader('DC_PROJECT/mismatch_grn.pdf',languages=['eng'])
grn=loader1.load()
loader2=UnstructuredPDFLoader('DC_PROJECT/mismatch_invoice.pdf',languages=['eng'])
invoice=loader2.load()
loader3=UnstructuredPDFLoader('DC_PROJECT/mismatch_po.pdf',languages=['eng'])
po=loader3.load()
raw_grn=grn[0].page_content
raw_invoice=invoice[0].page_content
raw_po=po[0].page_content

#creating class
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import Field,BaseModel
from langchain_core.prompts import PromptTemplate
class pdf(BaseModel):
    name:str=Field(description="The name of the item")
    quantity:int=Field(default=0,description="the quantity of the item")
    price:float=Field(default=0,description="the price of the item")
    vendor_mail:str=Field(default="himanshiarya172005@gmail.com", description="The email address of the vendor. Must not contain spaces. If no email is explicitly written in the document, output EXACTLY the word 'unknown'")
    invoice_no:int=Field(default=0,description="The invoice number")
    location:str=Field(default="000000",description="The address present in the invoice ")
    country:str=Field(default="NOTHING",description="the country present in the invoice")
    accountno:int=Field(default=0,description="the account number of the vendor in the invoice")
    invoicedate:str=Field(default="2026-01-01",description="the invoice date in the invoice pdf strictly in the YYYY-MM-DD format")
    typeof:str=Field(default="N/A",description="categorized the item strictly based on Professional Services,Technical Services or Standard Goods by looking into the invoice")
parser=PydanticOutputParser(pydantic_object=pdf)
prompt=PromptTemplate(
    template="Extract the name,quantity,price,vendor mail(should contain @in it) ,invoice number ,account number and invoice date (DO NOT ADD ANY NOTES,CONVERSATIONAL TEXT OR EXPLANATIONS BEFORE OR AFTER THE JSON .OUTPUT ONLY IN JSON ),from the following document text{text} \n{format_instructions}",
    input_variables=['text'],
    partial_variables={'format_instructions':parser.get_format_instructions()},
)
chain=prompt|model|parser
grn_data=chain.invoke({'text':raw_grn})
invoice_data=chain.invoke({'text':raw_invoice})
po_data=chain.invoke({'text':raw_po})

from langchain.tools import tool
#tool to compare invoice,grn,po
@tool
def compare(a:pdf,b:pdf,c:pdf)->str:
    """this tool is used to compare the purchase order,goods receipt note and the invoice to check the discrepancies."""
    if a.quantity==b.quantity and a.quantity==c.quantity and c.quantity==b.quantity  :
        return "No flag detection"
    else:
        return "flag detected"

#for email part
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
@tool 
def mailsender(vendor_mail:str,email:str)->str:
    """Use this tool only if "flag is detected".This sends the mail to the vendor about the mismatch """
    if "@" not in email or email.lower() == "unknown":
        print(f"⚠️ Cannot send email! The AI extracted an invalid email address: '{email}'")
        return "Failed to send email: Invalid email address."
    sender="editzzz193@gmail.com"
    password=os.getenv("EMAIL_PASSWORD")  #here we need to add os 
    msg=MIMEMultipart()
    msg["From"]=sender
    msg["To"]=vendor_mail
    msg["Subject"]="INVOICE DISCREPANCY ALERT"
    body="A mismatched was found in between the invoice and grn please look upto this issue and resolve it as soon as possible"
    msg.attach(MIMEText(body,"plain"))
    server=smtplib.SMTP("smtp.gmail.com",587)
    server.starttls()
    server.login(sender,password)
    server.send_message(msg)
    server.quit()
    print(f"email sending to :{email}") #f for formatting string 
    return "Email sended successfully"


import gspread #for google sheet part
from oauth2client.service_account import ServiceAccountCredentials
scope=[
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]
creds=ServiceAccountCredentials.from_json_keyfile_name(
    "DC_PROJECT/carbide-kayak-471419-j4-49a2032ba79b.json", 
    scope
)

client=gspread.authorize(creds)
sheet=client.open("records").sheet1
@tool
def googlesheetupdate(invoice_no:int,email:str,status:str,reason:str)->str:
    """Use this tool AT THE VERY END to log the final transaction status into the database."""
    sheet.append_row([invoice_no,email,status,reason])
    return "mission successfulllll!!!!"


#comparsion for fraud 
bank_statement=client.open("bank_history").sheet1
from datetime import datetime
@tool
def bankstatementcompare(acc1:int,invoice:str,email:str)->str:
    """This tool checks for fraud using the bank account and the invoice_date (Format: YYYY-MM-DD)."""
    rows=bank_statement.get_all_records()
    try:
        invoice_date=datetime.strptime(invoice,"%Y-%m-%d")
    except ValueError:
        # If the AI passes "unknown" or a bad date format, catch it here!
        print(f"⚠️ Warning: Invalid date format received from AI: '{invoice}'")
        sheet.append_row[invoice,email,"Blacklisted","FRAUD DETECTED. Vendor has been blacklisted. HALT PROCESS."]
        return "FRAUD ALERT / ERROR: The invoice date is missing or invalid. Manual review required."
    for row in rows:
        last_update=datetime.strptime(row[" Last_Updated "],"%Y-%m-%d")
        if row['Vendor_Email      ']==email:
            if acc1!=row["Bank_Account"] or invoice_date<last_update:
                sheet.append_row([invoice,email,"Blacklisted","FRAUD DETECTED. Vendor has been blacklisted. HALT PROCESS."])
                return "FRAUD DETECTED"
            return "SAFE"
        return "NOTHING FOUND"


#to check the geolocation
import requests #to get the internet access
@tool
def geolocation(vendor_location:str,country:str)->str:
    """Use this tool to verify if the vendor's postal PIN code is a real registered location or not. Pass the 6-digit PIN code"""
    indian_aliases = ["india", "ind", "in"]
    if country.lower() not in indian_aliases:
        return f"SAFE (INTERNATIONAL): Vendor is located in {country}. Indian PIN code check bypassed."
    try:
        url=f"https://api.postalpincode.in/pincode/{vendor_location}"
        response=requests.get(url).json() #the response we got from url
        status=response[0].get("Status")
        if status=="Success":
            post_office=response[0]["PostOffice"][0]
            district=post_office.get("District")
            state=post_office.get("State")
            return f"SAFE: Valid Location Found. Vendor is in {district},{state}."
        else:
            return "FRAUD DETECTED: The PIN code provided does not exist."
    except Exception as e:
        return f"Error connecting to location database: {e}" 
    
#creating first agentic ai
from langchain.agents import create_agent
agent1=create_agent(
    model=model,
    tools=[compare,mailsender,googlesheetupdate,bankstatementcompare,geolocation],
    system_prompt="""You are a strict financial auditor. Follow this exact logical flow. ONLY call ONE tool at a time. Wait for the result before taking the next step.
    STEP 1: Use the 'compare' tool to check the PO, GRN, and Invoice for mismatches.
    STEP 2: Read the 'compare' result:
    - IF 'flag detected' (mismatch): Use 'mailsender' tool to alert vendor. THEN use 'googlesheetupdate' (status: "DISCREPANCY", reason: "Document mismatch"). HALT process.
    - IF 'No flag detection': Proceed to STEP 3.

    STEP 3: Use the 'bankstatementcompare' tool.
    - IF 'FRAUD DETECTED': Use 'googlesheetupdate' (status: "BLACKLISTED", reason: "Bank Fraud"). HALT process.
    - IF 'SAFE': Proceed to STEP 4.

    STEP 4: Extract the postal PIN code AND country from the invoice address and use the 'geolocation' tool.
    - IF 'FRAUD DETECTED': Use 'googlesheetupdate' (status: "BLACKLISTED", reason: "Fake Address"). HALT process.
    - IF 'SAFE': Use 'googlesheetupdate' (status: "APPROVED", reason: "All security checks passed"). HALT process.
    """
)
user_message = f"Compare these documents: PO: {po_data}, Invoice: {invoice_data}, GRN: {grn_data},email :{invoice_data.vendor_mail}.FOLLOW YOUR SYSTEM INSTRUCTION EXACTLY"
result = agent1.invoke({'messages': [('user', user_message)]})
result1=result['messages'][-1].content
print(result['messages'][-1].content)


#about the tds reduction based on the type of service
sheet2=client.open("tds_teller").sheet1
@tool
def tdsdeduction(invoice:int,email:str,price:float,quantity:int,typeof:str)->str:
    """Use this tool to calculate the final payout after deducting TDS(tax).You must use this to calculate the net payable amount before the final approval .Also append it into the google sheet"""
    total_amount=price*quantity
    if typeof=="Professional":
        tax=total_amount*0.1
        pay=total_amount-tax
        sheet2.append_row([invoice,email,typeof,tax,pay])
        return f"the amount to be paid is {pay}"
    elif typeof=="Technical":
        tax=total_amount*0.02
        pay=total_amount-tax
        sheet2.append_row([invoice,email,typeof,tax,pay])
        return f"the amount to be paid is {pay}"
    elif typeof=="Goods":
        pay=total_amount
        sheet2.append_row([invoice,email,typeof,0,pay])
        return f"the amount to be paid is {pay}"


#to inform about the amount you have to pay to the vendor
@tool 
def mailinformer(qnt:int,name:str,invoice:int,email:str,pay:float,typeof:str,price:float,total:float,tax:float)->str:
    """Use this to inform the owner. You must provide the item name, quantity, unit price, calculated total, calculated tax, and final payout."""
    sender="editzzz193@gmail.com"
    password=os.getenv("EMAIL_PASSWORD")  #here we need to add os 
    msg=MIMEMultipart()
    msg["From"]=sender
    msg["To"]="editzzz193@gmail.com"
    msg["Subject"]="TOTAL AMOUNT TO PAY REPORT"
    body=f"""You have to pay rupees {pay} to vendor {email} as the final payment . We have already deducted the tds of {typeof}.
    Here is a summary of the payment:
    Invoice Number: {invoice}
    Vendor Email: {email}
    Vendor Name: {name}
    Item: {typeof}
    Quantity: {qnt}
    Unit Price: {price}
    Total Amount: ₹{total}
    Tax: {tax}
    Final Payout: ₹{pay}"""
    msg.attach(MIMEText(body,"plain"))
    server=smtplib.SMTP("smtp.gmail.com",587)
    server.starttls()
    server.login(sender,password)
    server.send_message(msg)
    server.quit()
    return "Email sended successfully"


#about credit line 
@tool
def creditline(invoice:int,email:str,pay:float,typeof:str)->str:
    """Use this tool ONLY if the final payout amount is GREATER THAN 50000. It requests a credit loan from the Finance Department to pay the vendor."""
    sender="editzzz193@gmail.com"
    password=os.getenv("EMAIL_PASSWORD")  #here we need to add os 
    msg=MIMEMultipart()
    msg["From"]=sender
    msg["To"]="himanshiarya172005@gmail.com"
    msg["Subject"]=f"CREDIT LINE REQUEST TO THE BANK FOR THE {invoice}"
    body=f"""FINANCE DEPARTMENT:
    We are requesting a short-term Line of Credit to cover a large approved invoice.
    Vendor: {email}
    Category: {typeof}
    Amount Needed: ₹{pay}
    Please approve the financing so we can process this B2B payment without draining cash reserves."""
    msg.attach(MIMEText(body,"plain"))
    server=smtplib.SMTP("smtp.gmail.com",587)
    server.starttls()
    server.login(sender,password)
    server.send_message(msg)
    server.quit()
    return "Email sended successfully"


#creating 2nd agentic ai
agent2=create_agent(
    model=model,
    tools=[tdsdeduction,mailinformer,creditline],
    system_prompt="""You are an autonomous Corporate Finance Agent.
    Your job is to process approved invoices.
    CRITICAL RULES:
    1. You MUST categorize the invoice item into exactly ONE of these three words: "Professional", "Technical", or "Goods".
    2. You MUST use the 'tdsdeduction' tool FIRST to calculate the tax and get the final payout amount.
    3. Look at the final payout amount returned by the tool:
    - IF the amount is GREATER THAN 50000: You MUST use the 'creditline' tool to ask the bank for a loan and also used the 'mailinformer' tool to notify the owner to pay.
    - IF the amount is 50000 OR LESS: You MUST use the 'mailinformer' tool to notify the owner to pay cash.
    Once the email is sent, provide a final summary."""
    )
if "APPROVED" in result1.upper() or "SAFE" in result1.upper() or "NOTHING FOUND" in result1.upper():
    print("\n✅ AGENT 1 APPROVED! HANDING OFF TO AGENT 2 (FINANCE)...")
    user_message_2 = f"The auditor approved this transaction. Please use the 'tdsdeduction' tool to process the payment. Here is the invoice data to extract the numbers from: {raw_invoice}"
    result2 = agent2.invoke({'messages': [('user', user_message_2)]})
    print(result2['messages'][-1].content)
else:
    print("\n🚨 Agent 1 found an issue (Fraud or Mismatch). Agent 2 (Finance) has been halted.")
