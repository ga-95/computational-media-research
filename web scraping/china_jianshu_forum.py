import traceback
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from webdriver_manager.chrome import ChromeDriverManager
import time,random
import pandas as pd
import os,sys
import warnings
import hashlib
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)
options=sys.argv[1]

driver=webdriver.Chrome(ChromeDriverManager().install())
driver.implicitly_wait(10)

#driver=webdriver.Firefox()
#driver.implicitly_wait(30)

review_count= 0
results = []
url="https://www.jianshu.com/search?q=%E2%80%9C%E6%96%B0%E6%95%99%E5%AE%97%E2%80%9D%E7%94%B5%E8%A7%86%E5%89%A7&page=100&type=note"
#url="https://www.jianshu.com/search?q=%E2%80%9C%E6%96%B0%E6%95%99%E5%AE%97%E2%80%9D%E7%94%B5%E8%A7%86%E5%89%A7&page=1&type=note"
time.sleep(random.randint(2,3))
if "forum" in options:
    print ("vado coi forum")
    driver.get(url)
    while True:
        time.sleep(random.randint(4,7))
        try:
            time.sleep(2)
            try:
                table_cont= driver.find_element_by_css_selector('div[class="search-content"]')
                mytable=table_cont.find_element_by_css_selector('ul[class="note-list"]')
                try:
                    titles = mytable.find_elements_by_css_selector('li')
                except:
                    titles = mytable.find_elements_by_css_selector('div[class="content"]')
                    #print(e)
                print(len(titles))
            except Exception as e:
                traceback.print_exc()
                #continue
            for title in titles:
                user = title.find_element_by_css_selector('div[class="info"]')
                user_name = user.find_element_by_css_selector('a[class="nickname"').text
                user_url = user.find_element_by_css_selector('a').get_attribute('href')
                rev_time = user.find_element_by_css_selector('span[class="time"]').text

                header= title.find_element_by_css_selector('a[class ="title"]')
                header_text= header.text
                header_link = header.get_attribute('href')

                text= title.find_element_by_css_selector('p[class ="abstract"]').text

                footer_cont= title.find_element_by_css_selector('div[class="meta"]')
                footer_str= footer_cont.text
                footer= footer_str.split(" ")
                views= footer[0]
                comments = footer[1]
                likes = footer[2]

                result_row = {"USERNAME": user_name, "USER_URL": user_url, "TITLE": header_text, "TEXT": text, "POST_LINK": header_link,
                    "DATE": rev_time, "VIEWS": views, "COMMENTS": comments, "LIKES": likes}
                review_count += 1
                print(f'review: {review_count}')
                print(result_row)
                results.append(result_row)

            results_pd = pd.DataFrame(results)
            results_pd.to_csv('jianshu_forum_newpope.tsv', sep="\t", encoding="utf-8", index=False, mode="a")
            scroll = driver.find_element_by_css_selector('body')
            scroll.send_keys(Keys.END)
            time.sleep(1)
            try:
                pagination= driver.find_element_by_css_selector('ul[class="pagination"')
                try:
                    nextpage = driver.find_element_by_css_selector("//*[contains(text(),'下一页')]")
                    #nextpage = pagination.find_element_by_xpath('/html/body/div/div/div[2]/div[2]/div[3]/ul/li[7]/a')
                except:
                    nextpage = pagination.find_element_by_xpath("//*[contains(text(), '下一页')]")
                nextpage.click()
                print("avanti")
            except Exception as e:
                print(e)
                break
            time.sleep(random.randint(4, 5))
        except Exception as e:
            print (e)
            break

    df=pd.read_csv('jianshu_forum_newpope.tsv',sep="\t")
    data_cleaned= df.drop_duplicates(subset=["POST_LINK"])
    data_cleaned.to_csv("jianshu_forum_newpope_clean.csv",sep="\t",index=False)

if "text" in options:
    dataframe=pd.read_csv("jianshu_forum_newpope_clean.csv",sep="\t")
    #dataframe = pd.read_csv("5G_2018_2021.csv")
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
        # print(dataframe.index)
        count += 1
        if count == 100:
            time.sleep(30)
        try:
            url=row['POST_LINK']
            driver.get(url)
            time.sleep(random.randint(6, 7))
            nomefileoutput = "jianshu_forum_newpope_clean_completo.csv"
            scroll = driver.find_element_by_css_selector('body')
            for k in range(3):
                scroll.send_keys(Keys.PAGE_DOWN)
                time.sleep(random.randint(2, 3))

            scroll.send_keys(Keys.END)
            time.sleep(random.randint(2, 3))
            '''for k in range(3):
                scroll.send_keys(Keys.PAGE_UP)
                time.sleep(random.randint(2, 3))'''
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
                print(e)
            print("commenti registrati:", num_comments)
            if int(num_comments) >0:
                print("vado coi commenti")
                #for k in range(10):
                    #scroll.send_keys(Keys.PAGE_DOWN)
                    #time.sleep(random.randint(2, 3))
                    #scroll.send_keys(Keys.END)

                comments = driver.find_elements_by_css_selector('div[id*="comment-"]')
                print("commenti trovati:", len(comments))
                results_tot = []
                for comment_index, comment in enumerate(comments):
                    if comment_index == 50:
                        time.sleep(15)
                    crittatore = hashlib.sha256()
                    #driver.execute_script('arguments[0].scrollIntoView();', comment)
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", comment)
                    print("comment #", comment_index)
                    try:
                        cont_comm_1 = comment.find_element_by_xpath(
                            ".//span[@aria-label='添加子评论']/parent::div/preceding-sibling::div[3]")
                    except:
                        cont_comm_1 = comment.find_element_by_xpath(
                            ".//span[@aria-label='点赞']/parent::div/parent::div//preceding-sibling::div[1]")
                    comment_text = cont_comm_1.text
                    try:
                        cont_comm_2 = comment.find_element_by_xpath(
                            ".//span[@aria-label='添加子评论']/parent::div/preceding-sibling::div[4]")
                    except:
                        cont_comm_2 = comment.find_element_by_xpath(
                            ".//span[@aria-label='点赞']/parent::div/parent::div//preceding-sibling::div[2]")
                    comment_date = cont_comm_2.text
                    try:
                        cont_comm_3 = comment.find_element_by_xpath(
                            ".//span[@aria-label='添加子评论']/parent::div/preceding-sibling::div[5]/a")
                    except:
                        cont_comm_3 = comment.find_element_by_xpath(
                            ".//span[@aria-label='点赞']/parent::div/parent::div//preceding-sibling::div[3]/a")
                    username = cont_comm_3.text
                    userurl = cont_comm_3.get_attribute('href')
                    crittatore.update(
                        userurl.encode('utf-16') + comment_date.encode('utf-16') + comment_text.encode('utf-16'))
                    main_id = crittatore.hexdigest()
                    posts_elements = {"FORUM_USERNAME": forum_username, "FORUM_USER_URL": forum_user_url,
                                      "TITLE": title, "TEXT": partial_text,
                                      "FULL_TEXT": full_text,
                                      "POST_LINK": post_link, "DATE": date, "VIEWS": post_view,
                                      "COMMENTS": num_comments,
                                      "LIKES": likes,
                                      "COMMENT_AUTHOR": username, "CMM_AUTHOR_LINK": userurl,
                                      "COMMENT_DATE": comment_date, "COMMENT_TEXT": comment_text,
                                      "ID": main_id, "PARENT": url}
                    posts_elements_df = pd.DataFrame([posts_elements])
                    print("processing post number:", str(post_counter), "commento principale")
                    print(posts_elements)
                    if not os.path.isfile(nomefileoutput):
                        posts_elements_df.to_csv(nomefileoutput, sep='\t', encoding="utf-8", index=False)
                    else:
                        posts_elements_df.to_csv(nomefileoutput, sep='\t', encoding="utf-8", index=False, mode="a",
                                                 header=False)

                    try:
                        cont_risps = comment.find_elements_by_css_selector('div[style*="margin-left: 10px"]')
                        print(f"repliche: {len(cont_risps)}")
                        if len(cont_risps) > 0:
                            for cont_risp in cont_risps:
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
                                    username.encode('utf-16') + comment_date.encode('utf-16') + comment_text.encode(
                                        'utf-16'))
                                rep_id = crittatore.hexdigest()

                                posts_elements = {"FORUM_USERNAME": forum_username, "FORUM_USER_URL": forum_user_url,
                                                  "TITLE": title, "TEXT": partial_text,
                                                  "FULL_TEXT": full_text,
                                                  "POST_LINK": post_link, "DATE": date, "VIEWS": post_view,
                                                  "COMMENTS": num_comments,
                                                  "LIKES": likes,
                                                  "COMMENT_AUTHOR": rep_username, "CMM_AUTHOR_LINK": rep_userurl,
                                                  "COMMENT_DATE": rep_date, "COMMENT_TEXT": rep_text,
                                                  "ID": rep_id, "PARENT": main_id}
                                posts_elements_df = pd.DataFrame([posts_elements])
                                print("processing post number:", str(post_counter), "risposta")
                                print(posts_elements)
                                if not os.path.isfile(nomefileoutput):
                                    posts_elements_df.to_csv(nomefileoutput, sep='\t', encoding="utf-8", index=False)
                                else:
                                    posts_elements_df.to_csv(nomefileoutput, sep='\t', encoding="utf-8", index=False,
                                                             mode="a",
                                                             header=False)
                        else:
                            #print("no risposte")
                            pass
                    except Exception as e:
                        print(e)
                        pass

                try:
                    pagination = driver.find_element_by_css_selector('ul[class="_13OjNv"')
                    try:
                        nextpage = pagination.find_element_by_css_selector("//*[contains(text(),'下一页')]")
                    except:
                        nextpage = pagination.find_element_by_xpath("//*[contains(text(), '下一页')]")
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", nextpage)
                    driver.execute_script(
                        "[].forEach.call(document.querySelectorAll('h1[class*=\"_2xr8G8\"]'), function (el) {el.style.visibility = 'hidden'});")
                    nextpage.click()
                    time.sleep(random.randint(6, 7))
                    print("avanti")
                except Exception as e:
                    print(e)
                    break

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
                if not os.path.isfile(nomefileoutput):
                    posts_elements_df.to_csv(nomefileoutput, sep='\t', encoding="utf-8", index=False)
                else:
                    posts_elements_df.to_csv(nomefileoutput, sep='\t', encoding="utf-8", index=False, mode="a",
                                             header=False)
        except Exception as e:
            print(e)



        #dataframe.drop(index, inplace=True)
        #dataframe.to_csv("jianshu_forum_newpope_clean.csv", index=False)

    print("finito")
    #driver.close()