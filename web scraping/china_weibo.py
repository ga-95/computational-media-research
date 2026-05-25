import traceback
import warnings
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
import time,random
import pandas as pd
import numpy
import os,sys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait as wait
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager
import hashlib
#C:\Users\gaiaa\AppData\Local\Google\Chrome\User Data\Default

is_more = False

url_db = pd.read_csv('weibo_urls_1.csv', sep=",")
#url_db = pd.read_excel('weibo_urls.xlsx')
#print(url_db)

while True:
    if not os.path.isfile('path.txt'):
        path=input("dimmi il tuo user profile path: ")
        try:
            path = path.replace("Default", "")
        except:
            pass
        path = path.replace("\\","\\\\")
        with open('path.txt', 'w+') as f:
            f.write(path)
        break
    else:
        with open('path.txt', "r") as f:
            path=f.read()
        break

options = webdriver.ChromeOptions()
options.add_argument(f"--user-data-dir={path}")
options.add_argument("--profile-directory=Default")
options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")

print("inizio install driver")
driver = webdriver.Chrome(ChromeDriverManager().install(), options=options)
print("fine install")
driver.implicitly_wait(7)
actions = ActionChains(driver)



for index, row in url_db.iterrows():
    url = row['URL']
    serie = row['SERIES']
    print(serie)
    m_nomefileoutput = "weibo_tweets_" + serie + ".csv"
    results = []
    driver.get(url)
    time.sleep(random.randint(4,7))
    old_reviews = []
    errors =0
    gia_fatti = []
    review_count = 0
    while True:
        try:
            body = driver.find_element_by_css_selector('body')
            #body.send_keys(Keys.END)
            for i in range (0,1):
                body.send_keys(Keys.PAGE_DOWN)
            time.sleep(random.randint(3, 5))
            reviews = driver.find_elements_by_css_selector('article[class*="Feed_normal"]')
            reviews= [x for x in reviews if x.text not in gia_fatti]
            review= reviews[0]
            driver.execute_script("arguments[0].scrollIntoView();", review)
            time.sleep(1)
            macro_cont = review.find_element_by_css_selector('div[class*="head_main"]')
            username = macro_cont.text.split("\n")[0].strip("\n")
            user_url = macro_cont.find_element_by_css_selector('a').get_attribute('href')
            container = review.find_element_by_css_selector('div[class="woo-box-flex woo-box-alignCenter woo-box-justifyCenter head-info_info_2AspQ"]')
            rev_time = container.text.split('来')[0]
            try:
                rev_time=rev_time.strip("已编辑")
            except:
                pass
            rev_url= container.find_element_by_css_selector('a').get_attribute('href')
            try:
                text = review.find_element_by_css_selector('div[class*="detail"]').text
            except Exception as e:
                print(e)
                input("WTF?")
                pass
            try:
                footer = review.find_element_by_css_selector('div[class="woo-box-item-flex"]')
            except:
                footer=review.find_element_by_css_selector('div[class="woo-box-flex"]')
            elements = footer.find_elements_by_css_selector('span[class="toolbar_num_JXZul"]')
            try:
                try:
                    retweet = elements[0].text
                except:
                    retweet=footer.text.split('\n')[0]
            except Exception as e:
                print(e)
                retweet=" "
            try:
                try:
                    num_comments = elements[1].text
                except:
                    num_comments=footer.text.split('\n')[1]
            except Exception as e:
                print(e)
                num_comments= " "
            try:
                try:
                    likes = footer.find_element_by_css_selector('span[class="woo-like-count"]').text
                except:
                    likes = footer.text.split('\n')[2]
            except Exception as e:
                print(e)
                likes=" "
            result_row = {"username": username, "user_url": user_url, "post_url": rev_url, "text": text,
                          "time": rev_time, "shares": retweet, "comments": num_comments, "likes": likes}
            review_count += 1
            print(f'review: {review_count}')
            print(result_row)
            results.append(result_row)
            results_pd = pd.DataFrame(results)
            results_pd.to_csv(m_nomefileoutput, sep="\t", encoding="utf-8", index=False, mode="a")
            #driver.execute_script("arguments[0].scrollIntoView();", review)
            time.sleep(1)
            old_reviews.append(review)
            gia_fatti.append(review.text)
        except Exception as e:
            #print(e)
            traceback.print_exc()
            errors+=1
            print(errors)
        if errors==20:
            break

    df = pd.read_csv(m_nomefileoutput, sep="\t", encoding="utf-8", index_col=False)
    df = df.drop_duplicates()
    df.to_csv("weibo_" + serie + "_tweets_clean.csv", sep="\t", encoding="utf-8", index=False)


