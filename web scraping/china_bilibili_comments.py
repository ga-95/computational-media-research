import traceback
import warnings
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
import time, random
import pandas as pd
import os, sys

warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager
import hashlib
#options = sys.argv[1]
'''if sys.argv[1]=="headless":
    options.headless = True
else:
    options.headless = False'''

driver = webdriver.Chrome(ChromeDriverManager().install())
# wait = wait(driver, 15)
driver.implicitly_wait(7)


def scrivi_dataset(posts_elements, nomefileoutput):
    posts_elements_df = pd.DataFrame([posts_elements])
    #print("processing post number:", str(post_counter))
    #print(posts_elements)
    if not os.path.isfile(nomefileoutput):
        posts_elements_df.to_csv(nomefileoutput, sep='\t', encoding="utf-8", index=False)
    else:
        posts_elements_df.to_csv(nomefileoutput, sep='\t', encoding="utf-8", index=False, mode="a",
                                 header=False)
    return posts_elements_df


def processa_commenti(p_driver, p_comments, nomefileoutput):
    results_tot = []
    comm_counter= 0
    for comment in p_comments:
        comm_counter +=1

        p_driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", comment)
        crittatore = hashlib.sha256()
        try:
            more = comment.find_element_by_css_selector('a[class="btn-more"]').click()
            print("more cliccato")
        except Exception as e:
            #print(e)
            print("no more")
            pass
        container = comment.find_element_by_css_selector('div[class="user"]')
        com_user = container.text
        comm_user_url = container.find_element_by_css_selector('a').get_attribute('href')
        comm_text = comment.find_element_by_css_selector('p[class="text"]').text
        comm_time = comment.find_element_by_css_selector('span[class="time"]').text
        info = comment.find_element_by_css_selector('div[class="info"]')
        try:
            comm_likes = info.find_element_by_css_selector('span[class="like"]').text
            comm_hates = info.find_element_by_css_selector('span[class="hate"]').text
        except:
            comm_likes = info.find_element_by_xpath('//*[@id="comment-wrapper"]/div/div/div[2]/div/div[4]/div/div[2]/div[2]/span[2]').text
            comm_hates = info.find_element_by_xpath('//*[@id="comment-wrapper"]/div/div/div[2]/div/div[4]/div/div[2]/div[2]/span[3]').text

        crittatore.update(
            comm_user_url.encode('utf-16') + comm_time.encode('utf-16') + comm_text.encode('utf-16'))
        main_id = crittatore.hexdigest()
        main_results = {"FORUM_USERNAME": forum_username, "TITLE": title, "TEXT": forum_text, "ARTICLE": article,
                        "FORUM_URL": url, "DATE": date, "RATING": rating,
                        "LIKES": likes,  "COMMENTS": num_comments,
                        "COMMENT_AUTHOR": com_user, "CMM_AUTHOR_LINK": comm_user_url,
                        "COMMENT_DATE": comm_time, "COMMENT_TEXT": comm_text, "COMMENT_LIKES": comm_likes,
                        "COMMENT_HATES": comm_hates, "ID": main_id, "PARENT": url}
        if main_results in results_tot:
            print("già fatto")
            continue
        else:
            #print (main_results)
            results_tot.append(main_results)
            scrivi_dataset(main_results, nomefileoutput)
            print("scritto post number:", str(post_counter), f"commento principale {comm_counter} su" ,len(p_comments))
            #print (f"total comments included:{len(results_tot)}")

        reply_box = comment.find_element_by_css_selector('div[class="reply-box"]')
        ans_count=0
        try:
            replies = reply_box.find_elements_by_css_selector('div[class="reply-item reply-wrap"]')
            if len(replies) > 0:
                for reply in replies:
                    ans_count +=1
                    crittatore = hashlib.sha256()
                    rep_username = reply.find_element_by_css_selector('div[class="user"]').text[0]
                    rep_url = reply.find_element_by_css_selector('a').get_attribute('href')
                    rep_text = reply.find_element_by_css_selector('span[class="text-con"]').text
                    rep_time = reply.find_element_by_css_selector('span[class="time"]').text
                    rep_info = reply.find_element_by_css_selector('div[class="info"]')
                    #print(rep_info.text)
                    try:
                        try:
                            rep_likes = rep_info.find_element_by_css_selector('span[class="like"]').text
                            rep_hates = rep_info.find_element_by_css_selector('span[class="hate"]').text
                        except:
                            #rep_likes = rep_info.find_element_by_xpath('//*[@id="comment-wrapper"]/div/div/div[2]/div/div[4]/div[2]/div[2]/div[3]/div[1]/div[2]/span[2]').text
                            rep_likes= rep_info.find_element_by_css_selector('#comment-wrapper > div > div > div.article-comment > div > div.comment-list > div:nth-child(2) > div.con > div.reply-box > div:nth-child(1) > div.info > span.like > span').text
                            #rep_hates = rep_info.find_element_by_xpath('//*[@id="comment-wrapper"]/div/div/div[2]/div/div[4]/div[2]/div[2]/div[3]/div[1]/div[2]/span[3]').text
                            rep_hates = rep_info.find_element_by_css_selector('#comment-wrapper > div > div > div.article-comment > div > div.comment-list > div:nth-child(2) > div.con > div.reply-box > div:nth-child(1) > div.info > span.hate').text
                    except:
                        rep_likes= 0
                        rep_hates=0
                    crittatore.update(
                        com_user.encode('utf-16') + comm_time.encode('utf-16') + comm_text.encode('utf-16'))
                    rep_id = crittatore.hexdigest()
                    ans_results = {"FORUM_USERNAME": forum_username, "TITLE": title, "TEXT": forum_text, "ARTICLE": article,
                                   "FORUM_URL": url, "DATE": date, "RATING": rating,"LIKES": likes,
                                   "COMMENTS": num_comments,
                                   "COMMENT_AUTHOR": rep_username, "CMM_AUTHOR_LINK": rep_url,
                                   "COMMENT_DATE": rep_time, "COMMENT_TEXT": rep_text, "COMMENT_LIKES": rep_likes,
                                   "COMMENT_HATES": rep_hates, "ID": rep_id, "PARENT": main_id}
                    if ans_results not in results_tot:
                        results_tot.append(ans_results)
                        scrivi_dataset(ans_results, nomefileoutput)
                        print("scritto post number:", str(post_counter), "risposta:", ans_count)
                        #print(ans_results)
                        #print(f"total comments included:{len(results_tot)}")
            else:
                pass
        except Exception as e:
            print("no repliche")
            traceback.print_exc()
            print(e)
            pass

    return results_tot


k_results_tot = []
#results_tot = []
dataframe=pd.read_csv("bilibili_forum_medici3.tsv",sep="\t")
post_counter = 0

for index, row in dataframe.iterrows():
    forum_username = dataframe.at[index, 'username']
    #forum_url = dataframe.at[index, 'forum_url']
    likes = dataframe.at[index, 'likes']
    num_comments = dataframe.at[index, 'comments']
    forum_text = dataframe.at[index, 'text']
    title = dataframe.at[index, 'title']
    article = dataframe.at[index, 'article']
    date = dataframe.at[index, 'time']
    rating = dataframe.at[index, 'rating_stars']
    url = dataframe.at[index, 'forum_url']
    m_nomefileoutput = "bilibili_medici3_comments_processed.csv"
    try:
        if os.path.isfile(m_nomefileoutput):
            dataset = pd.read_csv(m_nomefileoutput, sep='\t')
            # giafatti = list(dataset)
            giafatti = list(dataset["FORUM_URL"])
        else:
            giafatti=[]

        if url not in giafatti:
            print("post nuovo")
            driver.get(url)
            time.sleep(random.randint(6, 7))
            body = driver.find_element_by_css_selector('body')
            body.send_keys(Keys.END)
            #comments = []
            k_results_tot = []
            #old_comments = []

            post_counter += 1
            print(f"commenti registrati post {post_counter}:", num_comments)
            #print(type(num_comments))
            if int(num_comments) > 0:
                print("passo ai commenti")
                time.sleep(1.5)
                try:
                    body = driver.find_element_by_css_selector('body')
                    body.send_keys(Keys.END)
                    m_comments = driver.find_elements_by_css_selector('div[class="list-item reply-wrap "]')
                    '''print(len(m_comments))
                    n_comments = list(set(m_comments) - set(old_comments))
                    print(f"new comments:{len(n_comments)}")'''
                    risultati = processa_commenti(driver, m_comments, m_nomefileoutput)
                    #old_comments = n_comments
                    # print(risultati)
                    for x in risultati:
                        k_results_tot.append(x)
                except Exception as e:
                    traceback.print_exc()
                    print(e)

            else:
                posts_elements = {"FORUM_USERNAME": forum_username, "TITLE": title, "TEXT": forum_text, "ARTICLE": article,
                                   "FORUM_URL": url, "DATE": date, "RATING": rating,"LIKES": likes,
                                   "COMMENTS": num_comments,
                                  "COMMENT_AUTHOR": "None", "CMM_AUTHOR_LINK": "None",
                                  "COMMENT_DATE": "None", "COMMENT_TEXT": "None",
                                  "ID": "None", "PARENT": "None"}
                posts_elements_df = pd.DataFrame([posts_elements])
                print("processing post number:", str(post_counter), "no commenti")
                #print(posts_elements)
                if not os.path.isfile(m_nomefileoutput):
                    posts_elements_df.to_csv(m_nomefileoutput, sep='\t', encoding="utf-8", index=False)
                else:
                    posts_elements_df.to_csv(m_nomefileoutput, sep='\t', encoding="utf-8", index=False, mode="a",
                                             header=False)
    except Exception as e:
        traceback.print_exc()
        print(e)
        pass

df=pd.read_csv("bilibili_medici3_comments_processed.csv", sep='\t',encoding="utf-8")
df=df.drop_duplicates()
df.to_csv('bilibili_medici3_comments_processed_clean.csv',sep='\t',encoding="utf-8")


