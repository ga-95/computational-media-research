import traceback
from selenium.webdriver.common.by import By
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
import time,random
import pandas as pd
import os,sys
from selenium.webdriver.firefox.service import Service as FirefoxService
from webdriver_manager.firefox import GeckoDriverManager
import datetime,glob

import socket

driver = webdriver.Firefox(service=FirefoxService(GeckoDriverManager().install()))
options=sys.argv[1]
serie= sys.argv[2]

def cookies(driver):
    try:
        accept=driver.find_element(By.CSS_SELECTOR,'button[class="fc-button fc-cta-consent fc-primary-button"]').click()
    except:
        pass


import subprocess


def renew_ip_address():
    try:
        # Release the current IP address
        subprocess.run(["ipconfig", "/release"], check=True, capture_output=True)
        # Renew the IP address
        subprocess.run(["ipconfig", "/renew"], check=True, capture_output=True)
        print("IP address successfully renewed.")
    except subprocess.CalledProcessError as e:
        print(f"Error renewing IP address: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")


#genz: https://movie.douban.com/subject/35312037/discussion/
#together. https://movie.douban.com/subject/34991672/discussion/
#night https://movie.douban.com/subject/30377784/
#ebola: "https://movie.douban.com/subject/35312037/discussion/"
url="https://movie.douban.com/subject/30377784/discussion/"
if "forum" in options:
    print ("vado coi forum")
    driver.get(url)
    for k in range (0,1000,50):
        results_forum = []
        #print (k)
        time.sleep(random.randint(2,3))
        try:
            mytable=driver.find_element(By.CSS_SELECTOR,'table')
            try:
                #titles=mytable.find_elements(By.CSS_SELECTOR,'td[class="title"]')
                titles = mytable.find_elements(By.CSS_SELECTOR,
                    'tr[itemtype="http://schema.org/DiscussionForumPosting"]')
            except Exception as e:
                print(e)
                #titles=mytable.find_elements(By.CSS_SELECTOR,'tr[itemtype="http://schema.org/DiscussionForumPosting"]')

            table=pd.read_html(driver.page_source,header=0)[0]
            #print (table)
            print(len(titles))
        except Exception as e:
            traceback.print_exc()
            #print(e)
            #input()
            break
        for title in titles:
            try:
                tr = title.find_element(By.CSS_SELECTOR,'td')
                link = tr.find_element(By.CSS_SELECTOR,'a').get_attribute('href')
                results_forum.append(link)
            except:
                results_forum.append(title.find_element(By.CSS_SELECTOR,'a').get_attribute('href'))
        print (len(results_forum))

        table["url"]=results_forum
        print(table)
        #if not os.path.isfile('newpope.tsv'):
        table.to_csv(serie + '.tsv',sep="\t",encoding="utf-8",mode="a")

        scroll = driver.find_element(By.CSS_SELECTOR,'body')
        scroll.send_keys(Keys.END)
        time.sleep(1)
        try:
            try:
                next= driver.find_element(By.CSS_SELECTOR,'.group-topics-more > a:nth-child(1)')
            except:
                next = driver.find_element(By.CSS_SELECTOR,'.next > a:nth-child(2)')

            next.click()
            print("cliccato")
        except Exception as e:
            traceback.print_exc()
            print(e)
            break
        time.sleep(8)

    df_forum=pd.read_csv(serie + '.tsv',sep="\t",encoding="utf-8")
    df_forum=df_forum.drop_duplicates()
    df_forum.to_csv(serie + '_forum_clean.tsv',sep="\t",encoding="utf-8")
    print("finito coi forum")
    input()

if "clean" in options:
    df = pd.read_csv(serie + '_douban_reviews.tsv', sep="\t", encoding="utf-8")
    df = df.drop_duplicates()
    df.to_csv(serie + '_douban_reviews_clean.tsv', sep="\t", encoding="utf-8")


if "comments" in options:
    driver.get("https://accounts.douban.com/passport/login?source=movie")
    print (" PER FAVORE NON PREMERE INVIO PRIMA DI AUTENTICARSI!")
    print ("AUTENTICARSI NELLA PAGINA WEB E POI PREMERE INVIO")
    input()
    # time.sleep(10)
    #movies={"35041926": "ebola", "34991672": "together", "30377784": "night", "35312037":"genz"}
    #movies={"34991672": "together", "26683725": "surgeons", "5916347": "angelheart", "35067979": "heroes" }
    movies = {"35067979": "heroes"}
    status_list = ["P", "N", "F"]
    #status_list = ["F"]
    #sort_list = ["new_score", "follows", "time"]
    sort_list = ["new_score"]
    #percent_type_list = ["l", "m", "h"]
    percent_type_list=["l"]
    url_buffer=[]
    for key in movies:
        print(key)
        titolo=movies[key]
        print(titolo)
        for status in status_list:
            for percent_type in percent_type_list:
                for sort in sort_list:
                    url = f"https://movie.douban.com/subject/{key}/comments?status={status}&sort={sort}"
                    #url = f"https://movie.douban.com/subject/{key}/comments?percent_type={percent_type}&status={status}&sort={sort}"
                    #https://movie.douban.com/subject/34991672/comments?percent_type=m&amp;status=P&amp;sort=new_score
                    print(url)
                    if url in url_buffer:
                        print("messo nel buffer")
                        break
                    else:
                        url_buffer.append(url)
                    comments_count = 0

                    results = []
                    driver.get(url)
                    print("NUOVA CATEGORIA")
                    #input()
                    while True:
                        nextpage_errors=0
                        time.sleep(random.randint(4,7))
                        try:
                            cookies(driver)
                        except:
                            pass
                        try:
                            while True:
                                try:
                                    hostname = socket.gethostname()
                                    IPAddr = socket.gethostbyname(hostname)
                                    print("Your Computer Name is:" + hostname)
                                    print("Your Computer IP Address is:" + IPAddr)
                                    review_block=driver.find_element(By.CSS_SELECTOR,'div[id="comments"]')
                                    break
                                except:
                                    print ("NON HO TROVATO COMMENTS, RINNOVO IP")
                                    renew_ip_address()
                                    time.sleep(10)
                                    driver.get(url)
                                    time.sleep(random.randint(4,7))
                            reviews=review_block.find_elements(By.CSS_SELECTOR,'div[class="comment-item "]')
                            print(len(reviews))
                            for review in reviews:
                                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", review)
                                votes=review.find_element(By.CSS_SELECTOR,'span[class="comment-vote"]').text
                                try:
                                    rating=review.find_element(By.CSS_SELECTOR,'span[class*="allstar"]').get_attribute('class').split(' ')[0].split('r')[1]
                                except:
                                    rating = "no rating"
                                rev_time=review.find_element(By.CSS_SELECTOR,'span[class="comment-time "]').text
                                time.sleep(1)
                                user=review.find_element(By.CSS_SELECTOR,'div[class="avatar"]')
                                #time.sleep(1)
                                user_name_cont = review.find_element(By.CSS_SELECTOR,'span[class="comment-info"]')
                                user_name= user_name_cont.find_element(By.CSS_SELECTOR,'a').text
                                #print(user_name)
                                user_url=user.find_element(By.CSS_SELECTOR,'a').get_attribute('href')
                                time.sleep(0.5)
                                text=review.find_element(By.CSS_SELECTOR,'span[class="short"]').text
                                time.sleep(1)
                                result_row={"movie":titolo,"username":user_name,"user_url":user_url,"text":text,"time":rev_time,"rating":rating,"votes":votes}
                                comments_count +=1
                                print(f'review: {comments_count}')
                                print(result_row)
                                results.append(result_row)
                            results_pd=pd.DataFrame(results)
                            results_pd.to_csv(f"douban_comments_{titolo}_{status}_{sort}_TEMP.tsv",sep="\t",encoding="utf-8",index=False)
                            time.sleep(6)
                            while nextpage_errors < 10:
                                try:
                                    nextpage=driver.find_element(By.CSS_SELECTOR,'a[class="next"]')
                                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", nextpage)
                                    nextpage.click()
                                    print("avanti")
                                    break
                                except:
                                    nextpage_errors+=1
                            if nextpage_errors>=10:
                                #input("qui c'è stato un errore")
                                break
                        except Exception as e:
                            try:
                                cookies(driver)
                            except:
                                #break
                                continue
                            print (e)
                            input()

        files=glob.glob(f"douban_comments_{titolo}*_TEMP.tsv")
        ficacciademammeta=[]
        for file in files:
            ficacciademammeta.append(pd.read_csv(file,sep="\t",encoding="utf-8"))
        total=pd.concat(ficacciademammeta)
        total=total.drop_duplicates(subset=["movie","time","user_url","text"])
        now=datetime.datetime.now()
        total.to_excel(f"{titolo}_DOUBAN_COMMENTS.xlsx")

# 你没有权限访问这个页面。

if "aggrega" in options:
    files = glob.glob(f"douban_reviews_{serie}*_TEMP.tsv")
    print(files)
    ficacciademammeta = []
    for file in files:
        ficacciademammeta.append(pd.read_csv(file, sep="\t", encoding="utf-8"))
        print(ficacciademammeta)
    total = pd.concat(ficacciademammeta)
    total = total.drop_duplicates(subset=["movie", "time", "user_url", "text"])
    now = datetime.datetime.now()
    total.to_excel(f"{serie}_DOUBAN_REVIEWS.xlsx")


if "reviews" in options:
    driver.get("https://accounts.douban.com/passport/login?source=movie")
    print (" PER FAVORE NON PREMERE INVIO PRIMA DI AUTENTICARSI!")
    print ("AUTENTICARSI NELLA PAGINA WEB E POI PREMERE INVIO")
    input()
    # time.sleep(10)
    #movies={"35041926": "ebola", "34991672": "together", "30377784": "night", "35312037":"genz"}
    movies = {"5916347": "angelheart", "35067979": "heroes"}
    #movies={"35041926": "ebola", "30377784": "night", "35312037":"genz"}
    rates = [1,2,3,4,5]
    #https://movie.douban.com/subject/35041926/reviews?rating=5
    url_buffer=[]
    for key in movies:
        print(key)
        titolo=movies[key]
        print(titolo)
        text_buffer=[]
        for rate in rates:
            url = f"https://movie.douban.com/subject/{key}/reviews?rating={rate}"
            print(url)
            if url in url_buffer:
                print("messo nel buffer")
                break
            else:
                url_buffer.append(url)
            comments_count = 0
            results = []
            driver.get(url)
            print("NUOVA CATEGORIA")
            while True:
                nextpage_errors=0
                time.sleep(random.randint(4,7))
                try:
                    cookies(driver)
                except:
                    pass
                try:
                    while True:
                        body = driver.find_element(By.CSS_SELECTOR, 'body')
                        try:
                            hostname = socket.gethostname()
                            IPAddr = socket.gethostbyname(hostname)
                            print("Your Computer Name is:" + hostname)
                            print("Your Computer IP Address is:" + IPAddr)
                            review_block=driver.find_element(By.CSS_SELECTOR,'div[class="review-list  "]')
                            break
                        except:
                            print ("NON HO TROVATO COMMENTS, RINNOVO IP")
                            renew_ip_address()
                            time.sleep(10)
                            driver.get(url)
                            time.sleep(random.randint(4,7))
                    reviews=review_block.find_elements(By.CSS_SELECTOR,'div[class="main review-item"]')
                    print(len(reviews))
                    for review in reviews:
                        try:
                            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", review)
                        except:

                            body.send_keys(Keys.END)
                            for k in range(3):
                                body.send_keys(Keys.PAGE_DOWN)
                                time.sleep(random.randint(1, 2))
                        rating=rate
                        header= review.find_element(By.CSS_SELECTOR, 'div[class="main-bd"]')
                        review_url=header.find_element(By.CSS_SELECTOR, 'a').get_attribute('href')
                        rev_time=review.find_element(By.CSS_SELECTOR,'span[class="main-meta"]').text
                        time.sleep(1)
                        user= review.find_element(By.CSS_SELECTOR,'a[class="name"]')
                        user_name= user.text
                        #print(user_name)
                        user_url=user.get_attribute('href')
                        time.sleep(0.5)
                        try:
                            try:
                                engagement_class= review.find_element(By.CSS_SELECTOR, 'div[class="action"]')
                                likes=engagement_class.find_element(By.CSS_SELECTOR, 'a[class="action-btn up"]').text
                                dislikes=engagement_class.find_element(By.CSS_SELECTOR, 'a[class="action-btn down"]').text
                                responses=engagement_class.find_element(By.CSS_SELECTOR, 'a[class="reply "]').text.replace('回应', "")
                            except:
                                try:
                                    likes=review.find_element(By.CSS_SELECTOR, 'button[class*="btn useful_count "]').text
                                except:
                                    likes= review.find_element(By.CSS_SELECTOR, 'a[title="有用"]').text.replace('回应', "")
                                try:
                                    dislikes = review.find_element(By.CSS_SELECTOR, 'button[class*="btn useless_count  "]').text
                                except:
                                    dislikes= review.find_element(By.CSS_SELECTOR, 'a[title="没用"]').text
                                try:
                                    responses = review.find_element(By.CSS_SELECTOR,'a[class=*"reply"]').text.replace('回应', "")
                                except:
                                    responses=review.find_element(By.CSS_SELECTOR, 'a[class="reply cls_abnormal"]').text.replace('回应', "")
                                    # responses_class= review.find_elements(By.CSS_SELECTOR, 'a')
                                    # responses=responses_class[2].text.replace('回应', "")
                        except Exception as e:
                            print(e)
                            #input()
                            likes=''
                            dislikes=''
                            responses=''
                        try:
                            more=review.find_element(By.CSS_SELECTOR, 'a[class="unfold"]')
                            more.click()
                            time.sleep(1)
                        except Exception as e:
                            print(e)
                            pass
                        try:
                            try:
                                text=review.find_element(By.CSS_SELECTOR,'div[class="review-content clearfix"]').text
                            except:
                                body.send_keys(Keys.END)
                                for k in range(3):
                                    body.send_keys(Keys.PAGE_DOWN)
                                    time.sleep(random.randint(1, 2))
                                text = review.find_element(By.CSS_SELECTOR, 'div[class="review-content clearfix"]').text
                        except:
                            text = ""
                        if text in text_buffer:
                            break
                        else:
                            text_buffer.append(text)
                        time.sleep(1)
                        result_row={"movie":titolo,"review_url": review_url,"username":user_name,"user_url":user_url,"text":text,"time":rev_time,"rating":rating, "likes":likes, "dislikes":dislikes, "responses": responses}
                        comments_count +=1
                        print(f'review: {comments_count}')
                        print(result_row)
                        results.append(result_row)
                    results_pd=pd.DataFrame(results)
                    results_pd.to_csv(f"douban_reviews_{titolo}_{rate}_TEMP.tsv",sep="\t",encoding="utf-8",index=False)
                    time.sleep(6)
                    while nextpage_errors < 10:
                        try:
                            try:
                                nextpage=driver.find_element(By.CSS_SELECTOR,'span[class="next"]') #后页>
                                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", nextpage)
                                next= nextpage.find_element(By.LINK_TEXT, '后页>')
                                next.click()
                                print("avanti")
                                time.sleep(random.randint(1, 2))
                                break
                            except:
                                nextpage = driver.find_element(By.CSS_SELECTOR, 'span[class="next"]')
                                next= nextpage.find_element(By.CSS_SELECTOR, 'link[rel="next"]')
                                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next)
                                next.click()
                                time.sleep(random.randint(1, 2))
                                print("avanti")
                                break
                        except Exception as e:
                            nextpage_errors+=1
                            print(e)
                            #input()
                    if nextpage_errors>=10:
                        break
                except Exception as e:
                    try:
                        cookies(driver)
                    except:
                        continue
                    print (e)
                    #input()

        files=glob.glob(f"douban_reviews_{titolo}*_TEMP.tsv")
        ficacciademammeta=[]
        for file in files:
            ficacciademammeta.append(pd.read_csv(file,sep="\t",encoding="utf-8"))
        total=pd.concat(ficacciademammeta)
        total=total.drop_duplicates(subset=["movie","time","user_url","text", "review_url"])
        now=datetime.datetime.now()
        total.to_excel(f"{titolo}_DOUBAN_REVIEWS.xlsx")