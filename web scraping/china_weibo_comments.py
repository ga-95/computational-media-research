import glob
import traceback
import warnings
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
import time,random
import pandas as pd
import os,sys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait as wait
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager
import hashlib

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


def processa_commenti(p_driver, super_conts, nomefileoutput):
    results_tot = []
    old_comments = []
    comm_counter = 0
    sup_count = 0
    button_list =[]
    is_button = False
    try:
        if len(super_conts)>0:
            print(len(super_conts))
            for sup in super_conts:
                m_comments = sup.find_elements_by_css_selector('div[class="con1 woo-box-item-flex"]')
                for comment in m_comments:
                    list_m_comments.append(comment)
                n_comments = list(set(list_m_comments) - set(old_comments))
                #print(f"new comments:{len(n_comments)}")
                sup_count += 1
                #print("PASSO AL CONTAINER SUCCESSIVO:", sup_count, "/", len(super_conts))
                time.sleep(5)
                try:
                    try:
                        #button = sup.find_element_by_css_selector('a[href="javascript:;"]')
                        button = sup.find_element_by_css_selector('i[class="woo-font woo-font--caretDown"]')
                        #button = wait(driver, 10).until(EC.element_to_be_clickable((By.CSS_SELECTOR, '#scroller > div.vue-recycle-scroller__item-wrapper > div:nth-child(21) > div > div > div > div.list2 > div:nth-child(3) > div > a')))
                        print("button trovato")
                        button_list.append(button)
                    except:
                        button = sup.find_element_by_xpath('//*[contains(text(), "条回复")]')
                        #button = wait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[contains(text(), "条回复")]')))
                        print("button trovato")
                        button_list.append(button)
                    if len(button_list)>0:
                        is_button = True
                except Exception as e:
                    is_button = False
                    traceback.print_exc()
                #print(button_list)
                try:
                    for comment in m_comments:
                        comm_counter +=1
                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", comment)
                        crittatore = hashlib.sha256()
                        container = comment.find_element_by_css_selector('div[class="text"]')
                        com_user = container.find_element_by_css_selector('a').text
                        comm_user_url = container.find_element_by_css_selector('a').get_attribute('href')
                        #time.sleep(1.5)
                        while True:
                            try:
                                comm_text = str(container.text.split(":")[1:])
                                break
                            except:
                                break
                        info = comment.find_element_by_css_selector('div[class="info woo-box-flex woo-box-alignCenter woo-box-justifyBetween"]')
                        comm_time = info.find_element_by_css_selector('div').text
                        crittatore.update(
                            comm_user_url.encode('utf-16') + comm_time.encode('utf-16') + comm_text.encode('utf-16'))
                        main_id = crittatore.hexdigest()
                        main_results = {"FORUM_USERNAME": forum_username, "FORUM_USERURL": forum_user_url,"FORUM_URL": url,
                                        "TEXT": partial_text, "FULLTEXT": full_text, "DATE": date, "SHARES": shares,
                                        "LIKES": likes,  "COMMENTS": num_comments,
                                        "COMMENT_AUTHOR": com_user, "CMM_AUTHOR_LINK": comm_user_url,
                                        "COMMENT_DATE": comm_time, "COMMENT_TEXT": comm_text, "ID": main_id, "PARENT": url}

                        if main_results in results_tot:
                            print("già fatto")
                            continue
                        else:
                            print (main_results)
                            results_tot.append(main_results)
                            scrivi_dataset(main_results, nomefileoutput)
                            print("scritto post number:", str(post_counter), f", commento principale {comm_counter}")

                        time.sleep(2)
                        ans_count=0
                        if is_button == True:
                            ans_count_second = 0
                            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
                            #wait(driver, 10).until(EC.element_to_be_clickable(button))
                            button.click()
                            print("button cliccato")
                            time.sleep(3.5)
                            modal = driver.find_element_by_css_selector('div[class="woo-modal-main"]')
                            #print("entro nella window")
                            answers = modal.find_elements_by_css_selector(
                                'div[class="vue-recycle-scroller__item-view"]')  # item2
                            print(len(answers))
                            for answer in answers:
                                ans_count_second += 1
                                super_cont_1 = answer.find_element_by_css_selector('div[class="item2"]')
                                cont_ans = super_cont_1.find_element_by_css_selector('div[class="text"]')
                                win_rep_username = cont_ans.find_element_by_css_selector('a').text
                                win_rep_url = cont_ans.find_element_by_css_selector('a').get_attribute('href')
                                win_rep_text = cont_ans.text.split(":")[1:]
                                info_ans = answer.find_element_by_css_selector(
                                    'div[class="info woo-box-flex woo-box-alignCenter woo-box-justifyBetween"]')
                                win_rep_time = info_ans.find_element_by_css_selector('div').text
                                crittatore.update(
                                    com_user.encode('utf-16') + comm_time.encode('utf-16') + comm_text.encode(
                                        'utf-16'))
                                win_rep_id = crittatore.hexdigest()
                                ans_results_win = {"FORUM_USERNAME": forum_username,
                                                   "FORUM_USERURL": forum_user_url,
                                                   "FORUM_URL": url,
                                                   "TEXT": partial_text, "FULLTEXT": full_text, "DATE": date,
                                                   "SHARES": shares,
                                                   "LIKES": likes, "COMMENTS": num_comments,
                                                   "COMMENT_AUTHOR": win_rep_username, "CMM_AUTHOR_LINK": win_rep_url,
                                                   "COMMENT_DATE": win_rep_time, "COMMENT_TEXT": win_rep_text,
                                                   "ID": win_rep_id,
                                                   "PARENT": main_id}
                                if ans_results_win not in results_tot:
                                    results_tot.append(ans_results_win)
                                    scrivi_dataset(ans_results_win, nomefileoutput)
                                    print(ans_results_win)
                                    print("scritto post number:", str(post_counter), "risposta:",
                                          ans_count_second)
                                    #input()

                            try:
                                close = driver.find_element_by_css_selector(
                                    'i[class="woo-font woo-font--cross"]').click()
                            except:
                                close = driver.find_element_by_xpath(
                                    '//*[@id="app"]/div[1]/div[2]/div[2]/main/div[1]/div/div[2]/div[2]/div[3]/div/div[3]/div[1]/div/div[1]/div/div[2]/i').click()
                            print("chiusa finestra")
                            time.sleep(3)
                            #break
                        else:
                            #traceback.print_exc()
                            #pass
                            replies = sup.find_elements_by_css_selector('div[class="item2"]')
                            #print("comment:", comm_counter, "len replies", len(replies))
                            if len(replies) > 0:
                                try:
                                    for reply in replies:
                                        print("no window, vado classico")
                                        ans_count +=1
                                        crittatore = hashlib.sha256()
                                        time.sleep(0.75)
                                        cont = reply.find_element_by_css_selector('div[class="text"]')
                                        rep_username = cont.find_element_by_css_selector('a').text
                                        rep_url = cont.find_element_by_css_selector('a').get_attribute('href')
                                        try:
                                            rep_text = cont.text.split(":")[1:]
                                        except:
                                            rep_text = cont.text
                                        info = reply.find_element_by_css_selector(
                                            'div[class="info woo-box-flex woo-box-alignCenter woo-box-justifyBetween"]')
                                        rep_time = info.find_element_by_css_selector('div').text
                                        crittatore.update(
                                            com_user.encode('utf-16') + comm_time.encode('utf-16') + comm_text.encode('utf-16'))
                                        rep_id = crittatore.hexdigest()
                                        ans_results = {"FORUM_USERNAME": forum_username, "FORUM_USERURL": forum_user_url,"FORUM_URL": url,
                                                        "TEXT": partial_text, "FULLTEXT": full_text, "DATE": date, "SHARES": shares,
                                                        "LIKES": likes,  "COMMENTS": num_comments,
                                                       "COMMENT_AUTHOR": rep_username, "CMM_AUTHOR_LINK": rep_url,
                                                       "COMMENT_DATE": rep_time, "COMMENT_TEXT": rep_text, "ID": rep_id, "PARENT": main_id}
                                        if ans_results not in results_tot:
                                            results_tot.append(ans_results)
                                            scrivi_dataset(ans_results, nomefileoutput)
                                            print("scritto post number:", str(post_counter), "risposta:", ans_count)
                                            print(ans_results)
                                except Exception as e:
                                    print("no repliche")
                                    traceback.print_exc()
                                    print(e)
                                    pass

                except Exception as e:
                    #print("no repliche")
                    traceback.print_exc()
                    print(e)
                    pass
                old_comments = n_comments
        else:
            main_results = {"FORUM_USERNAME": forum_username, "FORUM_USERURL": forum_user_url, "FORUM_URL": url,
                            "TEXT": partial_text, "FULLTEXT": full_text, "DATE": date, "SHARES": shares,
                            "LIKES": likes, "COMMENTS": num_comments,
                            "COMMENT_AUTHOR": "None", "CMM_AUTHOR_LINK": "None",
                            "COMMENT_DATE": "None", "COMMENT_TEXT": "None", "ID": "None", "PARENT": "None"}

            if main_results in results_tot:
                print("già fatto")
                pass
            else:
                print(main_results)
                results_tot.append(main_results)
                scrivi_dataset(main_results, nomefileoutput)
                print("scritto post number:", str(post_counter), f", commento principale {comm_counter}")
    except Exception as e:
        traceback.print_exc()
        pass

    return results_tot


k_results_tot = []
files=glob.glob("*_tweets_clean.csv")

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

print("inizio install driver")
driver = webdriver.Chrome(ChromeDriverManager().install(), options=options)
print("fine install")
driver.implicitly_wait(10)

for file in files:
    print(file)
    nomefile=file.split(".")[0]
    #print(nomefile)
    luogo=nomefile.split("_")[0].replace(" ","_")
    #print(luogo)
    serie = nomefile.split("_")[1].replace(" ", "_")
    #print(serie)
    m_nomefileoutput = luogo + "_" + serie + "_comments_processed.csv"
    # print(m_nomefileoutput)
    dataframe = pd.read_csv(file, sep="\t")
    #print(dataframe)
    count = 0
    post_counter = 0
    #time.sleep(50)
    for index, row in dataframe.iterrows():
        forum_username = dataframe.at[index, 'username']
        forum_user_url = dataframe.at[index, 'user_url']
        likes = dataframe.at[index, 'likes']
        num_comments = dataframe.at[index, 'comments']
        shares = dataframe.at[index, 'shares']
        partial_text = dataframe.at[index, 'text']
        url = dataframe.at[index, 'post_url']
        #print(url)
        date = dataframe.at[index, 'time']
        if os.path.isfile(m_nomefileoutput):
            dataset_comm = pd.read_csv(m_nomefileoutput, sep='\t')
            # giafatti = list(dataset)
            giafatti = list(dataset_comm["FORUM_URL"])
        else:
            giafatti = []

        if url not in giafatti:
            #print("nuovo post")
            count += 1
            if count == 50:
                time.sleep(30)
            try:
                driver.get(url)
                time.sleep(random.randint(10, 14))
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
                comments = []
                k_results_tot = []
                list_m_comments =[]
                post_counter += 1
                try:
                    full_text = driver.find_element_by_css_selector('div[class="detail_wbtext_4CRf9"]').text
                except Exception as e:
                    full_text = driver.find_element_by_xpath('//*[@id="app"]/div[1]/div[2]/div[2]/main/div[1]/div/div[2]/article/div[2]/div/div[1]/div').text
                    pass
                # print("commenti registrati:", num_comments)
                if num_comments != "评论" or int(num_comments)>0:
                    while True:  # apriamo un while True per controllare la raccolta di commenti FINCHE' c'è un next; poi breakka
                        try:
                            try:
                                try:
                                    by_date = driver.find_element_by_css_selector('div[class="item"]').click()
                                except:
                                    by_date = driver.find_element_by_xpath('//*[@id="app"]/div[1]/div[2]/div[2]/main/div[1]/div/div[2]/div[2]/div[3]/div/div[1]/div/div[2]').click()
                            except:
                                pass
                            #print("by date cliccato")
                            time.sleep(random.randint(2, 3))
                            print(f"commenti registrati post {post_counter}:", num_comments)
                            body = driver.find_element_by_css_selector('body')
                            body.send_keys(Keys.END)
                            time.sleep(2)
                            for k in range(3):
                                body.send_keys(Keys.PAGE_UP)
                                time.sleep(random.randint(1, 2))
                            #body.send_keys(Keys.END)
                            '''for k in range(3):
                                body.send_keys(Keys.PAGE_UP)
                                time.sleep(random.randint(1, 2))'''
                            #m_super_conts = driver.find_elements_by_css_selector('div[class="vue-recycle-scroller__item-view"]') #vue-recycle-scroller__item-view
                            m_super_conts = driver.find_elements_by_css_selector('div[class="wbpro-scroller-item"]')
                            #print("superconts:" , len (m_super_conts))
                            risultati = processa_commenti(driver, m_super_conts, m_nomefileoutput)

                            # print(risultati)
                            for x in risultati:
                                k_results_tot.append(x)
                            break

                        except Exception as e:
                            traceback.print_exc()
                            print("niente commenti?")
                            break
                            # pass
                else:
                    posts_elements = {"FORUM_USERNAME": forum_username, "FORUM_USERURL": forum_user_url,"FORUM_URL": url,
                                    "TEXT": partial_text, "FULLTEXT": full_text, "DATE": date, "SHARES": shares,
                                    "LIKES": likes,  "COMMENTS": num_comments,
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
                traceback.print_exc()
            #
    df = pd.read_csv(m_nomefileoutput, sep='\t', encoding="utf-8")
    df = df.drop_duplicates(subset=["FORUM_USERNAME", "FORUM_USERURL","FORUM_URL",
                                    "TEXT", "FULLTEXT", "DATE", "SHARES",
                                    "LIKES",  "COMMENTS",
                                      "COMMENT_AUTHOR", "CMM_AUTHOR_LINK",
                                      "COMMENT_DATE", "COMMENT_TEXT"])
    df.to_csv("weibo_tweets_" + serie + "_comments_processed_clean.csv", sep='\t', encoding="utf-8")

    print("finito")
try:
    driver.close()
except:
    pass