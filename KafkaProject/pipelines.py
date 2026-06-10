from datetime import datetime,timedelta,UTC
from collections import defaultdict
import re

current_time = datetime.now(UTC)
last_hour = current_time - timedelta(hours=1)
last_day = current_time - timedelta(days=1)
DataType_Pipeline = [{
  "$unwind":"$Records",
  "$unwind":"$metadata"
                },
    {
        "$match": {
            "Records.eventName": { "$regex": "^ObjectCreated:",
                                   "$options": "i" }
        }
    },            
    {
      "$group":{
        "_id":"$Records.s3.bucket.name",
        "withCount":{
          "$sum":{
            "$cond":[
              {"$eq":["$metadata.Metadata",{}]},0,1
            ]
          }
        },
        "withoutCount":{
          "$sum":{
            "$cond":[
              {"$eq":["$metadata.Metadata",{}]},1,0
            ]
          }
        }
      }
    }
]

Size_Pipeline=[{
        "$unwind":"$Records"
        },
    {
        "$match": {
                "Records.eventName": { "$regex": "^ObjectCreated:",
                                "$options": "i" }
                    }
    },
    {
        "$group":{
            "_id":"$Records.s3.bucket.name",
            "size":{"$sum":"$Records.s3.object.size"}
        }
    }  
]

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

def satellite_sensor(records):
    counts = defaultdict(lambda: defaultdict(int))

    # Function to extract satellite and sensor from bucket name
    def extract_satellite_and_sensor(bucket_name):
        bucket_name = bucket_name.replace('-', '')  
        satellite = bucket_name[:3]
        sensor = bucket_name[3:]  
        if satellite=="nis":
            satellite=bucket_name[:5]
            sensor=bucket_name[5:]  
        return satellite, sensor

    # Iterate through each record and process the bucket names
    for record in records:
        bucket_name = record['Records'][0]['s3']['bucket']['name']
        satellite, sensor = extract_satellite_and_sensor(bucket_name)
        counts[satellite][sensor] += 1  
    counts_for_template={
        satellite: {
            'sensors':dict(sensors),
            'sensor_keys':list(sensors.keys()),
            'sensor_values':list(sensors.values())
        }
        for satellite,sensors in counts.items()
    }
    return counts_for_template

    