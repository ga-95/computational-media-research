import traceback
import warnings
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
import time,random
import pandas as pd
import os,sys
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager
import hashlib
options=sys.argv[1]
driver = webdriver.Chrome(ChromeDriverManager().install())
#wait = wait(driver, 15)
driver.implicitly_wait(7)


forum_results= []
results_tot = []
post_counter=0
url="https://www.bilibili.com/bangumi/media/md28233421/?spm_id_from=666.25.b_6d656469615f6d6f64756c65.2#long"
if "forum" in options:
    print ("vado coi forum")
    m_nomefileoutput = "bilibili_forum_medici3.tsv"
    driver.get(url)
    time.sleep(random.randint(6, 7))
    action = ActionChains(driver)
    try:
        block = driver.find_element_by_css_selector('div[class="review-list-wrp type-long"]')
        forums = block.find_elements_by_css_selector('li[class="clearfix"]')
        #print(len(forums))
        for forum in forums:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", forum)
            post_counter += 1
            vote_block = forum.find_element_by_css_selector('span[class="review-stars"]')
            stars_cl = vote_block.find_elements_by_css_selector('i[class="icon-star icon-star-light"]')
            stars = len(stars_cl)
            #print(stars)
            macro_cont = forum.find_element_by_css_selector('div[class="review-author-info"]').text
            rev_time = macro_cont.splitlines()[1]
            username = macro_cont.splitlines()[0]

            forum_cont= forum.find_element_by_css_selector('div[class="review-title"]')
            forum_title = forum_cont.text
            text = forum.find_element_by_css_selector('div[class="review-content"]').text
            time.sleep(1)
            footer = forum.find_element_by_css_selector('div[class="review-data"]')
            likes= footer.find_element_by_css_selector('div[class="review-data-like"]').text
            num_comments= footer.find_element_by_css_selector('div[class="review-data-comment"]').text
            lamerda=driver.find_elements_by_css_selector('a[href*="/v/game/match"]')

            for element in lamerda:
                driver.execute_script("""var element = arguments[0];element.parentNode.removeChild(element);""", element)
            driver.execute_script("arguments[0].scrollIntoView();", forum_cont.find_element_by_css_selector('span'))
            
            time.sleep(0.3)
            action.move_to_element(forum_cont.find_element_by_css_selector('span')).perform()
           # action.move_by_offset(-40, -40).perform()

            try:
                forum_cont.find_element_by_css_selector('span').click()
            except:
                driver.execute_script("arguments[0].click();", forum_cont.find_element_by_css_selector('span'))

            time.sleep(random.randint(4, 7))
            driver.switch_to.window(driver.window_handles[1])
            time.sleep(0.5)
            forum_url= driver.current_url
            #print(forum_url)
            container = driver.find_element_by_css_selector('div[class="article-up-info"]')
            try:
                avatar_cont = container.find_element_by_css_selector('div[class="avatar-container"]')
            except:
                avatar_cont = container.find_element_by_css_selector('div[class="up-left"]')
            try:
                user_url_cont = avatar_cont.find_element_by_css_selector('div[class="up - name - pannel"]')
            except:
                user_url_cont = avatar_cont.find_element_by_xpath('//*[@id="app"]/div/div[3]/div[1]/div[2]/div[1]/div[2]/div[1]')
            user_url = user_url_cont.find_element_by_css_selector('a').get_attribute('href')
            article = driver.find_element_by_css_selector('div[id="article-content"]').text
            result_row = {"username": username, "forum_url": forum_url, "title": forum_title, "text": text,
                          "article": article, "time": rev_time, "rating_stars": stars, "likes": likes,
                          "comments": num_comments}
            print("processing post number:", str(post_counter))
            print(result_row)

            riga = pd.DataFrame([result_row])
            if os.path.isfile(m_nomefileoutput):
                riga.to_csv(m_nomefileoutput, sep="\t", encoding="utf-8", mode="a", header=False, index=False)
            else:
                riga.to_csv(m_nomefileoutput, sep="\t", encoding="utf-8", index=False)

            #forum_results.append(result_row)
            driver.close()
            driver.switch_to.window(driver.window_handles[0])

    except Exception as e:
        print(e)

    df_forum = pd.read_csv(m_nomefileoutput, sep="\t", encoding="utf-8")
    df_forum = df_forum.drop_duplicates()
    df_forum.to_csv('bilibili_forum_medici3.tsv', sep="\t", encoding="utf-8")
    print("finito coi forum")

    input()


review_count = 0
review_url = "https://www.bilibili.com/bangumi/media/md28233421/?spm_id_from=666.25.b_6d656469615f6d6f64756c65.2#short"
results = []
if "review" in options:
    try:
        driver.get(review_url)
        time.sleep(random.randint(4,7))
        old_reviews = []
        errors=0
        while True:
            try:
                body = driver.find_element_by_css_selector('body')
                body.send_keys(Keys.END)
                # time.sleep(10)
                '''for k in range(3):
                    body.send_keys(Keys.PAGE_DOWN)
                    time.sleep(random.randint(1, 2))
                    body.send_keys(Keys.PAGE_UP)'''

                #body.send_keys(Keys.END)
                time.sleep(random.randint(1, 2))
                '''for k in range(3):
                    body.send_keys(Keys.PAGE_UP)
                    
                    time.sleep(random.randint(1, 2))'''
                try:
                    review_block= driver.find_element_by_css_selector('div[class="review-list-wrp type-short"]')
                    reviews=review_block.find_elements_by_css_selector('li[class="clearfix"]')
                    print(len(reviews))
                    print(len(old_reviews))
                    #n_reviews = list(set(old_reviews) - set(reviews))
                    n_reviews = list(set(reviews) - set(old_reviews))
                    #print(n_reviews)
                    print(f"new comments:{len(n_reviews)}")
                    #input()
                    if len(n_reviews)==0:
                        errors+=1
                        pass
                    else:
                        errors=0
                    print("errors", errors)
                    if errors==10:

                        print ("Finished comments, for 10 times I couldn't find new ones")
                        results_pd = pd.DataFrame(results)
                        results_pd.to_csv('bilibili_reviews_short_medici3.tsv', sep="\t", encoding="utf-8", index=False, mode="a")
                        break
                    for review in n_reviews:
                        #review_count=+ 1
                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", review)
                        rev_vote_block = review.find_element_by_css_selector('span[class="review-stars"]')
                        stars_cl = rev_vote_block.find_elements_by_css_selector('i[class="icon-star icon-star-light"]')
                        stars = len(stars_cl)
                        macro_cont = review.find_element_by_css_selector('div[class="review-author-info"]').text
                        rev_time = macro_cont.splitlines()[1]
                        username = macro_cont.splitlines()[0]
                        text = review.find_element_by_css_selector('div[class="review-content"]').text
                        #time.sleep(1)
                        footer = review.find_element_by_css_selector('div[class="review-data"]')
                        likes = footer.find_element_by_css_selector('div[class="review-data-like"]').text
                        result_row = {"username": username, "text": text,
                                      "time": rev_time, "rating_stars": stars, "likes": likes}
                        review_count += 1
                        print(f'review: {review_count}')
                        print(result_row)
                        results.append(result_row)
                        results_pd = pd.DataFrame(results)
                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", review)
                        old_reviews.append(review)
                    print("nuove old reviews:", len(old_reviews))
                except Exception as e:
                    print(e)
                    pass

            except Exception as e:
                traceback.print_exc()
                print("niente commenti?")
                break
    except Exception as e:
        print(e)

#driver.quit()
df=pd.read_csv('bilibili_reviews_short_medici3.tsv',sep="\t",encoding="utf-8")
df=df.drop_duplicates()
df.to_csv('bilibili_reviews_short_medici3_clean.tsv',sep="\t",encoding="utf-8")