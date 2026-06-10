from flask import Flask, render_template , url_for, request, redirect, jsonify, session
from pymongo import MongoClient,DESCENDING
from bson import ObjectId
from datetime import datetime,timedelta,UTC
from pipelines import DataType_Pipeline ,Size_Pipeline , satellite_sensor
import re
app = Flask(__name__)
app.secret_key="hemang&arushima"
client = MongoClient('mongodb://10.1.11.224:27017/')  
db = client['DPQAS']  
collection = db['notification_collection']
current_time = datetime.now(UTC)
last_hour = current_time - timedelta(hours=1)
last_day = current_time - timedelta(days=1)
RECORDS=[]
buckets=[]
RECORD_COUNT=0

def fetch_records(request):
    records=[]
    satellite_name=request.form.get('satellite-name')
    sensor_name=request.form.get('sensor-name')
    event_type=request.form.get('event-type')
    start_date=request.form.get('start-date')
    end_date=request.form.get('end-date')
    filter_dict={}
    pattern=fr"{re.escape(satellite_name)}-?{re.escape(sensor_name)}"
    if satellite_name:
        filter_dict["Records.s3.bucket.name"]={ "$regex": pattern,
                                "$options": "i" }
    # if sensor_name:
    #     filter_dict["Records.s3.bucket.name"]= { "$regex": f"{sensor_name}$",
    #                             "$options": "i" }
        # print("3")
    if event_type:
        filter_dict["Records.eventName"]= { "$regex": f"^{event_type}",
                                "$options": "i" }
    if start_date:
        filter_dict["Records.eventTime"]= { "$gte":start_date }
    if end_date:
        filter_dict["Records.eventTime"]= { "$lte":end_date }
    result=collection.find(filter_dict)
    for l in result:
        key=l['Records'][0]["s3"]["object"]['key'].replace("%2F",'/')
        event_time=l["Records"][0]["eventTime"]
        bucket_name=l["Records"][0]["s3"]["bucket"]["name"]
       
        try:
            user_metadata=str(l['metadata']['Metadata'])
            if user_metadata=="{}":
                user_metadata="-"
        except:
            user_metadata="-"
        # print(str(user_metadata))
        records.append({
            'bucket_name': bucket_name,
            'event_time': event_time,
            'object_name': key.split('/')[-1],  
            'path_in_bucket': "NA" if ("/".join(key.split('/')[:-1])+'/')=="/" else ("/".join(key.split('/')[:-1])+'/'),  # Assuming key represents path in bucket
            'event_name':l['Records'][0]['eventName'],
            'user_metadata': "-" if user_metadata=={} else user_metadata
            
        })
    # print(records[0])
    return records[::-1],len(records)

def size_pipeline():
    sizebuckets=[]
    gbcounts=[]    
    result=collection.aggregate(Size_Pipeline)
    for bucket in result:
        sizebuckets.append(bucket["_id"])
        gbcounts.append(float(bucket["size"]/1000000000))
    return sizebuckets, gbcounts

def datatype_pipeline():
    databuckets=[]
    fredcounts=[]
    otscounts=[]
    result=collection.aggregate(DataType_Pipeline)
    for bucket in result:
        databuckets.append(bucket['_id'][0])
        fredcounts.append(bucket['withCount'])
        otscounts.append(bucket['withoutCount'])
    return databuckets, fredcounts, otscounts

def time_pipeline():
    global last_day,last_hour
    timebuckets=[]
    last1=[]
    last24=[]
    TimePipeline = [
        {
            "$match": {
                "Records.eventName": { "$regex": "^ObjectCreated:",
                                    "$options": "i" }
            }
        },  
        {
            "$match": {
                "$or": [
                    {
                        "Records.eventTime": {
                            "$gte": last_hour.isoformat()  # Filter for events within the last hour
                        }
                    },
                    {
                        "Records.eventTime": {
                            "$gte": last_day.isoformat()  # Filter for events within the last day
                        }
                    }
                ]
            }
        },
        {
            "$unwind": "$Records"  # Unwind the Records array to process each event
        },
        {
            "$match": {
                "$or": [
                    {
                        "Records.eventTime": {
                            "$gte": last_hour.isoformat()  # Filter for events within the last hour
                        }
                    },
                    {
                        "Records.eventTime": {
                            "$gte": last_day.isoformat()  # Filter for events within the last day
                        }
                    }
                ]
            }
        },
        {
            "$group": {
                "_id": "$Records.s3.bucket.name",  # Group by bucket name
                "lastHourCount": {
                    "$sum": {
                        "$cond": [
                            {"$gte": ["$Records.eventTime", last_hour.isoformat()]}, 1, 0
                        ]
                    }
                },
                "lastDayCount": {
                    "$sum": {
                        "$cond": [
                            {"$gte": ["$Records.eventTime", last_day.isoformat()]}, 1, 0
                        ]
                    }
                }
            }
        }
    ]

    result=collection.aggregate(TimePipeline)
    for bucket in result:
        timebuckets.append(bucket["_id"])
        last1.append(bucket['lastHourCount'])
        last24.append(bucket['lastDayCount'])
    return timebuckets, last1, last24

def chart_data_loader(collection):
    data={}
    sizebuckets,gbcounts=size_pipeline()
    databuckets,fredcounts,otscounts=datatype_pipeline()
    timebuckets,last1,last24=time_pipeline()
    global buckets
    buckets=sizebuckets
    sizes=zip(sizebuckets,gbcounts)
    for bucket,size in sizes:
        data[bucket]={"size":size}
    for bucket,fred in zip(databuckets,fredcounts):
        data[bucket]["fred"]=fred
    for bucket,ots in zip(databuckets,otscounts):
        data[bucket]["ots"]=ots
    if len(last1)>0:
        for bucket,last in zip(timebuckets,last1):
            data[bucket]["last1"]=last
        print("here")
    else:
        for buck in buckets:
            data[buck]['last1']=0
    if len(last24)>0:
        for bucket,last in zip(timebuckets,last24):
            data[bucket]["last24"]=last
    else:
        for buck in buckets:
            data[buck]['last24']=0
    
    return data

def del_noti(object_id):
    del_records=[]
    object_id=ObjectId(object_id)
    records=collection.find({"_id":{"$gt":object_id},"Records.eventName":"ObjectRemoved:Delete"})
    # records=collection.find({"_id":{"$gt":object_id},"Records.s3.bucket.name":"test","Records.eventName":"ObjectRemoved:Delete"})
    # records=collection.find({"_id":{"$gt":object_id}})
    # records=collection.find({"_id":{"$gt":object_id},"Records.s3.bucket.name":"test"})
    # print(object_id)
    for rec in records:
        del_records.append({
            "Bucket Name":rec["Records"][0]["s3"]["bucket"]["name"],
            "Event Time":rec["Records"][0]["eventTime"],
            "Key":rec['Records'][0]["s3"]["object"]['key'].replace("%2F",'/')
        })
    session["latest_obj"]=str(collection.find_one(sort=[('_id',DESCENDING)])['_id'])
    return del_records


@app.route('/records',methods=['POST','GET'])
def records():
    global RECORDS,buckets,RECORD_COUNT
    # RECORDS,record_count=fetch_records(request)
    return render_template('records.html', records=RECORDS, buckets=buckets, count=RECORD_COUNT)
    
@app.route('/',methods=['POST','GET'])
def dashboard():
    sizebuckets,gbcounts=size_pipeline()
     # print(sizebuckets, gbcounts)
     # print(sizebuckets,gbcounts)
    databuckets,fredcounts,otscounts=datatype_pipeline()
    timebuckets,last1,last24=time_pipeline()
    records=collection.find({
        
            "Records.eventName": { "$regex": "^ObjectCreated:",
                                   "$options": "i" }
        }
    )
    satcounts=satellite_sensor(records)
    global buckets
    buckets=sizebuckets
    # print(counts)
    data={
        "sizebuckets":sizebuckets,
        "gbcounts":gbcounts,
        "fredcounts":fredcounts,
        "otscounts":otscounts,
        "databuckets":databuckets,
        "timebuckets":timebuckets,
        "last1":last1,
        "last24":last24
        
    }
    # data=chart_data_loader(collection)
    session["latest_obj"]=str(collection.find_one(sort=[('_id',DESCENDING)])['_id'])
    # count=request.args.get('count',type=int)
    return render_template('dashboard.html',data=data,satcounts=satcounts)

@app.route('/filterRecords',methods=['POST'])
def filterRecords():
    global RECORDS,RECORD_COUNT
    RECORDS,RECORD_COUNT=fetch_records(request)
    # print(RECORDS[0])
    # return redirect(url_for('dashboard',count=record_count))
    return jsonify(counts=RECORD_COUNT)

@app.route('/refresh',methods=["POST"])
def refresh():
    sizebuckets,gbcounts=size_pipeline()
     # print(sizebuckets, gbcounts)
     # print(sizebuckets,gbcounts)
    databuckets,fredcounts,otscounts=datatype_pipeline()
    timebuckets,last1,last24=time_pipeline()
    records=collection.find({
        
            "Records.eventName": { "$regex": "^ObjectCreated:",
                                   "$options": "i" }
        }
    )
    satcounts=satellite_sensor(records)
    global buckets
    buckets=sizebuckets
    # print(counts)
    data={
        "sizebuckets":sizebuckets,
        "gbcounts":gbcounts,
        "fredcounts":fredcounts,
        "otscounts":otscounts,
        "databuckets":databuckets,
        "timebuckets":timebuckets,
        "last1":last1,
        "last24":last24
        
    }
    del_notif=del_noti(session["latest_obj"])
    # print(len(del_notif))
    return jsonify(data=data,satcounts=satcounts,noti_data=del_notif)

if __name__ == "__main__":
     app.run(debug=False)






