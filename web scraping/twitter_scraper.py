import pandas as pd

import twint
import time
import pandas
import datetime

since = "2022-05-18 00:00:00"
until = "2022-11-30 23:59:00"
c = twint.Config()
c.Pandas = True
c.Debug = True
#c.Limit = 10000
#c.Search = 'blocco181'
c.Search = 'this england AND bojo'
c.Since = since
c.Until = until
c.Store_csv = True
#time.sleep(2)
c.Custom_csv = ["id", "user_id", "username", "date", "tweet", "hashtags", "nlikes", "nreplies", "nretweets"]
c.Output = "this england_ bojo.csv"
try:
    twint.run.Search(c)
except Exception as e:
    print(e)
# twint.run.Search(c)


#test_df = twint.storage.panda.Tweets_df
# test_df = twint.storage.panda.Tweets_df.drop_duplicates(subset=['id'])
# print(test_df)
# test_df.to_excel("sanremo_2022_5_febbraio.xlsx")

#
# c.Output = ("sanremo22_5_febbraio.csv")
# file = pd.read_csv("sanremo22_5_febbraio.csv")
# print(file)

