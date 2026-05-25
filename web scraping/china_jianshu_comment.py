from selenium import webdriver
import random, time, traceback
from webdriver_manager.chrome import ChromeDriverManager
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait as wait
import time, random
import pandas as pd
import os, sys, difflib
import warnings
import hashlib

warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)

def scrivi_dataset(posts_elements, nomefileoutput):
    posts_elements_df = pd.DataFrame([posts_elements])
    print("processing post number:", str(post_counter), "commento principale")
    print(posts_elements)
    if not os.path.isfile(nomefileoutput):
        posts_elements_df.to_csv(nomefileoutput, sep='\t', encoding="utf-8", index=False)
    else:
        posts_elements_df.to_csv(nomefileoutput, sep='\t', encoding="utf-8", index=False, mode="a",
                                 header=False)
    return posts_elements_df

def processa_commenti(p_driver, p_comments, nomefileoutput):
    results_tot = []
    '''if os.path.isfile(nomefileoutput):
		dataset = pd.read_excel(nomefileoutput)
	#giafatti = list(dataset)
		giafatti =[]
		for index, rows in dataset.iterrows():
			my_list = [rows.username, rows.userurl, rows.datetime, rows.text, rows.id, rows.parent]
			giafatti.append(my_list)
		#print(giafatti)'''
    for comment_index, comment in enumerate(p_comments):
        crittatore = hashlib.sha256()
        # driver.execute_script('arguments[0].scrollIntoView();',comment)
        p_driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", comment)
        print("comment #", comment_index)
        try:
            cont_comm_1 = comment.find_element_by_xpath(
                ".//span[@aria-label='添加子评论']/parent::div/preceding-sibling::div[3]")
        except:
            cont_comm_1 = comment.find_element_by_xpath(
                ".//span[@aria-label='点赞']/parent::div/parent::div//preceding-sibling::div[1]")
        comment_text = cont_comm_1.text
        # print(comment_text)
        # input()
        try:
            cont_comm_2 = comment.find_element_by_xpath(
                ".//span[@aria-label='添加子评论']/parent::div/preceding-sibling::div[4]")
        except:
            cont_comm_2 = comment.find_element_by_xpath(
                ".//span[@aria-label='点赞']/parent::div/parent::div//preceding-sibling::div[2]")
        comment_date = cont_comm_2.text
        #time.sleep(random.randint(2, 3))
        try:
            cont_comm_3 = comment.find_element_by_xpath(
                ".//span[@aria-label='添加子评论']/parent::div/preceding-sibling::div[5]/a")
        except:
            cont_comm_3 = comment.find_element_by_xpath(
                ".//span[@aria-label='点赞']/parent::div/parent::div//preceding-sibling::div[3]/a")
        username = cont_comm_3.text
        userurl = cont_comm_3.get_attribute('href')
        crittatore.update(userurl.encode('utf-16') + comment_date.encode('utf-16') + comment_text.encode('utf-16'))
        main_id = crittatore.hexdigest()
        main_results = {"FORUM_USERNAME": forum_username, "FORUM_USER_URL": forum_user_url,
                          "TITLE": title, "TEXT": partial_text,
                          "FULL_TEXT": full_text,
                          "POST_LINK": post_link, "DATE": date, "VIEWS": post_view,
                          "COMMENTS": num_comments,
                          "LIKES": likes,
                          "COMMENT_AUTHOR": username, "CMM_AUTHOR_LINK": userurl,
                          "COMMENT_DATE": comment_date, "COMMENT_TEXT": comment_text,
                          "ID": main_id, "PARENT": url}
        if main_results in results_tot:
            print("già fatto")
            continue
        else:
            #print (main_results)
            results_tot.append(main_results)
            scrivi_dataset(main_results, nomefileoutput)
            print (f"total comments included:{len(results_tot)}")


        try:
            cont_risps = comment.find_elements_by_css_selector('div[style*="margin-left: 10px"]')
            print(f"repliche: {len(cont_risps)}")
            if len(cont_risps) > 0:
                for cont_risp in cont_risps:
                    p_driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", cont_risp)
                    # print (cont_risp.text)
                    # input()
                    crittatore = hashlib.sha256()
                    rep_username = cont_risp.find_element_by_css_selector('a').text
                    rep_userurl = cont_risp.find_element_by_css_selector('a').get_attribute('href')
                    rep_date = cont_risp.find_element_by_css_selector('time').text
                    container_replica = cont_risp.find_element_by_xpath("./parent::div/parent::div")
                    # comment_text=container_replica.text
                    comment_text_container = container_replica.find_element_by_xpath(
                        ".//span[@aria-label='回复评论'][last()]/parent::div/parent::div/preceding-sibling::div[1]")  # sibling div allo stesso livello ma prima di 1
                    rep_text = comment_text_container.text
                    crittatore.update(
                        username.encode('utf-16') + comment_date.encode('utf-16') + comment_text.encode('utf-16'))
                    rep_id = crittatore.hexdigest()
                    ans_results = {"FORUM_USERNAME": forum_username, "FORUM_USER_URL": forum_user_url,
                                                  "TITLE": title, "TEXT": partial_text,
                                                  "FULL_TEXT": full_text,
                                                  "POST_LINK": post_link, "DATE": date, "VIEWS": post_view,
                                                  "COMMENTS": num_comments,
                                                  "LIKES": likes,
                                                  "COMMENT_AUTHOR": rep_username, "CMM_AUTHOR_LINK": rep_userurl,
                                                  "COMMENT_DATE": rep_date, "COMMENT_TEXT": rep_text,
                                                  "ID": rep_id, "PARENT": main_id}
                    if ans_results not in results_tot:
                        results_tot.append(ans_results)
                        scrivi_dataset(ans_results, nomefileoutput)
                        #print(ans_results)
                        print (f"total comments included:{len(results_tot)}")

            else:
                pass
        except Exception as e:
            print ("no repliche")
            print(e)
            pass

    return results_tot
driver = webdriver.Chrome(ChromeDriverManager().install())
wait = wait(driver, 15)
driver.implicitly_wait(7)
comments = []
k_results_tot = []
old_comments=[]

dataframe=pd.read_csv("jianshu_forum_youngpope_clean.csv",sep="\t")
count = 0
post_counter = 0
for index, row in dataframe.iterrows():
    forum_username = dataframe.at[index, 'USERNAME']
    forum_user_url = dataframe.at[index, 'USER_URL']
    likes = dataframe.at[index, 'LIKES']
    num_comments = dataframe.at[index, 'COMMENTS']
    post_view = dataframe.at[index, 'VIEWS']
    partial_text = dataframe.at[index, 'TEXT']
    title = dataframe.at[index, 'TITLE']
    post_link = dataframe.at[index, 'POST_LINK']
    date = dataframe.at[index, 'DATE']
    url = row['POST_LINK']
    m_nomefileoutput = "jianshu_forum_youngpope_comments_processed.csv"

    if os.path.isfile(m_nomefileoutput):
        dataset_comm = pd.read_csv(m_nomefileoutput, sep='\t')
        # giafatti = list(dataset)
        giafatti = list(dataset_comm["POST_LINK"])
    else:
        giafatti = []

    if url not in giafatti:
        print("nuovo post")
        count += 1
        if count == 100:
            time.sleep(30)
        try:
            driver.get(url)
            time.sleep(random.randint(6, 7))
            body = driver.find_element_by_css_selector('body')
            body.send_keys(Keys.END)
            # time.sleep(10)
            for k in range(3):
                body.send_keys(Keys.PAGE_DOWN)
                time.sleep(random.randint(1, 2))
            body.send_keys(Keys.END)
            for k in range(3):
                body.send_keys(Keys.PAGE_UP)
                time.sleep(random.randint(1, 2))
            # input()
            comments = []
            k_results_tot = []
            old_comments = []

            post_counter += 1
            try:
                button= driver.find_element_by_css_selector('button[class="ant-btn nP21pp"]')
                button.click()
                #print("button premuto")
            except:
                pass
                #print("no button")
            try:
                full_text= driver.find_element_by_css_selector('article[class="_2rhmJa"]').text
            except Exception as e:
                #print(e)
                pass
            #print("commenti registrati:", num_comments)
            if int(num_comments) >0:
                while True:  # apriamo un while True per controllare la raccolta di commenti FINCHE' c'è un next; poi breakka
                    try:
                        print(f"commenti registrati post {post_counter}:", num_comments)
                        body = driver.find_element_by_css_selector('body')
                        body.send_keys(Keys.END)
                        # time.sleep(10)
                        for k in range(3):
                            body.send_keys(Keys.PAGE_DOWN)
                            time.sleep(random.randint(1, 2))
                        body.send_keys(Keys.END)
                        for k in range(3):
                            body.send_keys(Keys.PAGE_UP)
                            time.sleep(random.randint(1, 2))
                        m_comments = driver.find_elements_by_css_selector('div[id*="comment-"]')
                        #print(len(m_comments))
                        n_comments = list(set(m_comments) - set(old_comments))
                        print(f"new comments:{len(n_comments)}")
                        # input()
                        #for indice_commento_nuovo, commento_nuovo in enumerate(n_comments):
                            #print(commento_nuovo.text)
                        risultati = processa_commenti(driver, n_comments, m_nomefileoutput)
                        old_comments = n_comments
                        # print(risultati)
                        for x in risultati:
                            k_results_tot.append(x)

                        try:
                            pagination = driver.find_element_by_css_selector('ul[class="_13OjNv"')
                            nextpage = wait.until(EC.element_to_be_clickable((By.XPATH, "//*[contains(text(),'下一页')]")))
                            try:
                                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", nextpage)
                                driver.execute_script(
                                    "[].forEach.call(document.querySelectorAll('h1[class*=\"_2xr8G8\"]'), function (el) {el.style.visibility = 'hidden'});")
                                nextpage.click()
                                time.sleep(random.randint(4, 10))
                            except Exception as e:
                                #print(e)
                                pass
                        except Exception as e:
                            #print(e)
                            #traceback.print_exc()
                            print("niente next, passo alla scrittura")
                            #input()
                            break


                    except Exception as e:
                        #traceback.print_exc()
                        print("niente commenti?")
                        break
                        #pass
            else:
                posts_elements = {"FORUM_USERNAME": forum_username, "FORUM_USER_URL": forum_user_url, "TITLE": title,
                                  "TEXT": partial_text,
                                  "FULL_TEXT": full_text,
                                  "POST_LINK": post_link, "DATE": date, "VIEWS": post_view, "COMMENTS": num_comments,
                                  "LIKES": likes,
                                  "COMMENT_AUTHOR": "None", "CMM_AUTHOR_LINK": "None",
                                  "COMMENT_DATE": "None", "COMMENT_TEXT": "None",
                                  "ID": "None", "PARENT": "None"}
                posts_elements_df = pd.DataFrame([posts_elements])
                print("processing post number:", str(post_counter), "no commenti")
                print(posts_elements)
                if not os.path.isfile(m_nomefileoutput):
                    posts_elements_df.to_csv(m_nomefileoutput, sep='\t', encoding="utf-8", index=False)
                else:
                    posts_elements_df.to_csv(m_nomefileoutput, sep='\t', encoding="utf-8", index=False, mode="a",
                                             header=False)
        except Exception as e:
            print(e)
        #
        #dataframe.drop(index, inplace=True)
        #dataframe.to_csv("jianshu_forum_youngpope_clean.csv", sep="\t", index=False)

df=pd.read_csv("jianshu_forum_youngpope_comments_processed.csv", sep='\t',encoding="utf-8")
df=df.drop_duplicates()
df.to_csv('jianshu_forum_youngpope_comments_processed_clean.csv',sep='\t',encoding="utf-8")

print("finito")
driver.close()