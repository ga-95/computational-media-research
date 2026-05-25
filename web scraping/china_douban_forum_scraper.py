#scraper per scaricare le discussioni all'interno di una lista di forum douban

import traceback
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.firefox.options import Options
import time,random
import pandas as pd
import os,sys
from datetime import datetime, timedelta
import glob
from random import randint
from selenium.webdriver.firefox.options import Options
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)
options = Options()
from selenium.webdriver.firefox.service import Service as FirefoxService
from webdriver_manager.firefox import GeckoDriverManager


if sys.argv[1]=="headless":
    options.headless = True
else:
    options.headless = False

driver = webdriver.Firefox(service=FirefoxService(GeckoDriverManager().install()), options=options)
files=glob.glob("*forum_clean.tsv")
print(files)
#driver = webdriver.Firefox(options=options)
# driver.get("https://www.douban.com")
# time.sleep(2)
for file in files:
    print("NUOVO FILE")
    nomefile=file.split(".")[0]
    #print(nomefile)
    luogo=nomefile.split("_")[0].replace(" ","_")
    #print(luogo)
    nomefile_output = luogo + "_forum_commenti.csv"
    print(nomefile_output)
    dataframe= pd.read_csv(file, sep="\t")
    comment_count= 0
    forum_count = 0
    if os.path.isfile(nomefile_output):
        dataset = pd.read_csv(nomefile_output, sep="\t", encoding="utf-8")
        giafatti = list(dataset["forum_url"])
        print(len(giafatti))
    else:
        giafatti=[]
    dataframe['回应'] = dataframe['回应'].fillna(0)
    for index, row in dataframe.iterrows():
        print((row["回应"]))
        if int(row["回应"])>0:
            print(f'siamo a: {forum_count} su {len(dataframe["url"])}')
            url = row['url']
            if url in giafatti:
                print("già fatto")
                continue
            # driver.quit()
            # os.system("kill -9 $(ps -x|grep firefox)")
            # driver = webdriver.Firefox(service=FirefoxService(GeckoDriverManager().install()), options= options)
            while True:
                try:
                    url = row['url']
                    driver.get(url)
                    time.sleep(randint(5, 7))
                    forum_count +=1
                    break
                except Exception as e:
                    print ("errore di connessione")
                    print (e)
                    driver.quit()
                    #driver = webdriver.Firefox(options=options)
                    driver = webdriver.Firefox(service=FirefoxService(GeckoDriverManager().install()), options=options)
                    time.sleep(30)
            if forum_count %40==0:
                    time.sleep(60)

            time.sleep(randint(1, 2))
            try:
                article= driver.find_element_by_css_selector('div[class="article"]')
            except:
                break
            try:
                titolo = driver.find_element_by_css_selector('#link-report > div:nth-child(2)').text
            except:
                # titolo_cont = driver.find_element_by_css_selector('div[id="content"]')
                # titolo = titolo_cont.find_element_by_css_selector('h1').text
                titolo= driver.find_element_by_xpath('//*[@id="link-report"]/div[2]/p[1]').text
            time.sleep(randint(1, 2))
            try:
                first_author = driver.find_element_by_css_selector('#link-report > div.post-author > div.post-author-info')
            except:
                first_author= driver.find_element_by_css_selector('h3')
            try:
                first_author_info= first_author.find_element_by_css_selector('span[class="post-author-name"]')
                first_author_name= first_author_info.text
                first_author_url= first_author_info.find_element_by_css_selector('a').get_attribute('href')
                first_author_date = first_author.find_element_by_css_selector('span[class="post-publish-date"]').text
            except:
                first_author_name = first_author.find_element_by_css_selector('a').text
                first_author_url = first_author.find_element_by_css_selector('a').get_attribute('href')
                time.sleep(0.25)
                first_author_date= first_author.find_element_by_css_selector('span[class="create-time color-green"]').text
            time.sleep(randint(1, 2))
            #print(first_author_name, first_author_url, first_author_date)
            # try:
            #     box = article.find_element_by_css_selector('div[class="topic-content"]')
            #     first_comment = box.find_element_by_css_selector('p').text
            # except:
            #     first_comment = "no first comment"
            # #print(first_comment)
            # time.sleep(randint(2, 3))

            try:
                comments_box = driver.find_element_by_css_selector('div[id="comments"]')
                comments = comments_box.find_elements_by_css_selector('div[class="comment-item"]')
            except:
                comments_box = driver.find_element_by_css_selector('ul[id="comments"]')
                comments = comments_box.find_elements_by_css_selector('li[class="clearfix comment-item reply-item "]')
            print(f'numero commenti: {len(comments)}')
            time.sleep(0.5)
            if len(comments) > 0:
                for comment in comments:
                    try:
                        report_box = comment.find_element_by_css_selector('div[class="content report-comment"]')
                    except:
                        report_box = comment.find_element_by_css_selector('div[class="reply-doc content"]')
                    try:
                        author_cont= report_box.find_element_by_css_selector('div[class="author"]')
                    except:
                        author_cont= report_box.find_element_by_css_selector('div[class ="bg-img-green"]')
                    date= author_cont.find_element_by_css_selector('span').text
                    author_url = author_cont.find_element_by_css_selector('a').get_attribute('href')
                    author_name = author_cont.find_element_by_css_selector('a').text
                    try:
                        author_text = author_cont.find_element_by_css_selector('p').text
                    except:
                        try:
                            author_text = comment.find_element_by_css_selector('p[class=" reply-content"]').text
                        except:
                            author_text_cont = comment.find_element_by_css_selector('div[class="content report-comment"]')
                            author_text= author_text_cont.find_element_by_css_selector('p').text
                    try:
                        likes=report_box.find_element_by_css_selector('a[rel= "nofollow"]').text
                    except:
                        likes= report_box.find_element_by_css_selector('div[class="operation-div"]').text
                        #likes= report_box.find_element_by_xpath('//*[@id=*]/a[1]/text()[2]')
                    #print(likes)

                    result_row = {"forum_title": titolo, "forum_url": url, "forum_author": first_author_name,
                                  "forum_author_url": first_author_url, "forum_date": first_author_date,
                                  "username": author_name, "user_url": author_url, "text": author_text, "time": date,
                                  "likes": likes}
                    print(result_row)
                    riga = pd.DataFrame([result_row])
                    if os.path.isfile(nomefile_output):
                        riga.to_csv(nomefile_output, sep="\t", encoding="utf-8", mode="a", header=False, index=False)
                    else:
                        riga.to_csv(nomefile_output, sep="\t", encoding="utf-8", index=False)
            else:
                #print(e)
                date= "None"
                author_url= "None"
                author_name ="None"
                author_text= "None"
                time.sleep(1)
                try:
                    like_class= driver.find_element_by_css_selector('div[class="action-react"]')
                    likes= like_class.find_element_by_css_selector('a[class="react-btn react-like j a_show_login"]').text
                except:
                    likes = "None"
                #print(likes)
                result_row = {"forum_title": titolo, "forum_url": url, "forum_author": first_author_name,
                              "forum_author_url": first_author_url, "forum_date": first_author_date,
                              "username": author_name, "user_url": author_url, "text": author_text, "time": date,
                              "likes": likes}
                #print("no comments")
                print(result_row)
                riga = pd.DataFrame([result_row])
                if os.path.isfile(nomefile_output):
                    riga.to_csv(nomefile_output, sep="\t", encoding="utf-8", mode="a", header=False, index=False)
                else:
                    riga.to_csv(nomefile_output, sep="\t", encoding="utf-8", index=False)
                time.sleep(randint(2, 3))

    data_cleaned=pd.read_csv(nomefile_output,sep="\t").drop_duplicates()
    data_cleaned.to_csv(nomefile_output.split(".")[0]+"_clean.csv",sep="\t",index=False)

 



