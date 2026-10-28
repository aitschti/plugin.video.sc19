import os
import sys
import json
from time import time
import xbmc
import xbmcgui
import xbmcaddon
import xbmcplugin
import re
import urllib.parse
import urllib.error
import socket
from resources.lib import proxy_module
from resources.lib import utils as sc19


# Common config constants (avilable in all modules)
ADDON_NAME = "plugin.video.sc19"
ADDON_SHORTNAME = "SC19"
ADDON = xbmcaddon.Addon(id=ADDON_NAME)

from resources.lib.lang import L

# Module specific constants
SNAPSHOT_IMAGE = "https://img.doppiocdn.net/{0}/thumbs/{1}/{2}_webp"

# Global proxy instance
_proxy_instance = None

# Addon init
PLUGIN_ID = int(sys.argv[1])

# Paths
ART_FOLDER = ADDON.getAddonInfo('path') + '/resources/media/'

# API endpoints
API_ENDPOINT_MODELS = "https://stripchat.com/api/front/models"
API_ENDPOINT_MODELS_FILTER = "https://stripchat.com/api/front/models?&limit={0}&offset={1}&primaryTag={2}&filterGroupTags=[[\"{3}\"]]&sortBy={4}"
API_ENDPOINT_MODEL_WITH_ID  = "https://stripchat.com/api/front/v2/models/{0}/cam"
API_ENDPOINT_MEMBERS_WITH_ID = "https://stripchat.com/api/front/models/{0}/members"
API_ENDPOINT_ALBUMS_WITH_ID = "https://stripchat.com/api/front/v2/users/{0}/albums"
API_ENDPOINT_ALBUM_WITH_ID = "https://stripchat.com/api/front/users/{0}/albums/{1}/photos"
API_ENDPOINT_VIDEOS_WITH_ID = "https://stripchat.com/api/front/v2/users/{0}/videos"
API_ENDPOINT_SEARCH = "https://stripchat.com/api/front/v4/models/search/group/username?query={0}&primaryTag={1}&limit=99"

# Site specific constants
LIST_LIMITS = [10, 25, 50, 75, 99]
LIST_LIMIT = LIST_LIMITS[ADDON.getSettingInt('list_limit')]
SORT_BY_OPTIONS = ["stripRanking", "trending"]
SORT_BY_STD = SORT_BY_OPTIONS[ADDON.getSettingInt('sort_by')]
PRIMARY_TAG = "girls"
DEL_THUMBS_ON_STARTUP = ADDON.getSettingBool('del_thumbs_on_startup')

# Threading
MAX_WORKERS = ADDON.getSettingInt('max_workers')

USER_STATES = {
    'public' : '',
    'private' : 'pvt',
    'p2p' : 'p2p',
    'virtualPrivate' : 'vPvt',
    'groupShow' : 'group',
    'p2pVoice' : 'p2pV',
    'idle' : 'idle',
    'off' : 'off',
    'unknown' : '???'
}
USER_STATES_NICE = {
    'public' : L(30570, "Public"),
    'private' : L(30571, "Private Session"),
    'p2p' : L(30572, "Peer2Peer Session"),
    'virtualPrivate' : L(30573, "Private Session (VR)"),
    'groupShow' : L(30574, "Group Show"),
    'p2pVoice' : L(30575, "Peer2Peer Session (VR)"),
    'idle' : L(30576, "Public Idle"),
    'off' : L(30577, "Offline"),
    'unknown' : L(30578, "Unknown")
}

# Tuples for menu and categories on site
SITE_MENU = ((L(30520, "Categories - Girls"), "sitecat=cats-f", L(30527, "Show girls cams only.")), 
             (L(30521, "Categories - Couples"), "sitecat=cats-c", L(30528, "Show couples cams only.")), 
             (L(30522, "Categories - Guys"), "sitecat=cats-m", L(30529, "Show guys cams only.")), 
             (L(30523, "Categories - Trans"), "sitecat=cats-t", L(30530, "Show trans cams only.")),
             (L(30041, "Favourites"), "favourites", L(30531, "Favourites list. Online status will be checked on opening the list.")),
             (L(30524, "Search"), "fuzzy/girls", L(30532, "Search for cams. Girls only. Search for other genres with search in each category.")),
             (L(30525, "Search Exact"), "search", L(30533, "Search for an exact username.\nA little more info about cam than normal search.")),
             (L(30526, "Tools"), "sitecat=tools", L(30534, "Some tools for cleanup and favourites."))
             )
SITE_CATS_F     = ((L(30524, "Search"), "fuzzy/girls", L(30535, "Search for cams in girls category")),
                   (L(30539, "All"), "category/girls", ""),
                   (L(30541, "Recommended"), "category/girls/recommended", ""),
                   (L(30542, "VR cams"), "category/girls/autoTagVr", ""),
                   (L(30540, "New cams"), "category/girls/autoTagNew", ""),
                   (L(30543, "Teen 18-21"), "category/girls/ageTeen", ""),
                   (L(30544, "Young 22-34"), "category/girls/ageYoung", ""),
                   (L(30545, "MILF"), "category/girls/ageMilf", ""),
                   (L(30546, "Mature"), "category/girls/ageMature", ""),
                   (L(30547, "Granny"), "category/girls/ageOld", ""),
                   (L(30548, "Arab"), "category/girls/ethnicityMiddleEastern", ""),
                   (L(30549, "Asian"), "category/girls/ethnicityAsian", ""),
                   (L(30550, "Ebony"), "category/girls/ethnicityEbony", ""),
                   (L(30551, "Indian"), "category/girls/ethnicityIndian", ""),
                   (L(30552, "Latina"), "category/girls/ethnicityLatino", ""),
                   (L(30553, "White"), "category/girls/ethnicityWhite", ""))
SITE_CATS_M     = ((L(30524, "Search"), "fuzzy/men", L(30536, "Search for cams in men category")),
                   (L(30539, "All"), "category/men", ""),
                   (L(30540, "New cams"), "category/men/autoTagNew", ""))
SITE_CATS_C     = ((L(30524, "Search"), "fuzzy/couples", L(30537, "Search for cams in couples category")),
                   (L(30539, "All"), "category/couples", ""),
                   (L(30540, "New cams"), "category/couples/autoTagNew", ""))
SITE_CATS_T     = ((L(30524, "Search"), "fuzzy/trans", L(30538, "Search for cams in trans category")),
                   (L(30539, "All"), "category/trans", ""),
                   (L(30540, "New cams"), "category/trans/autoTagNew", ""))
SITE_TOOLS = ((L(30554, "Backup Favourites"), "tool=fav-backup", L(30559, "Backup favourites (Set backup location in settings first).")),
              (L(30555, "Restore Favourites"), "tool=fav-restore", L(30560, "Restore your favourites from backup location.")),
              (L(30556, "Delete Thumbnails"), "tool=thumbnails-delete", L(30561, "Delete cached stripchat related thumbnail files and database entries.")),
              (L(30557, "Update Model IDs"), "tool=fav-update", L(30562, "Update favourites DB (model IDs).")),
              (L(30558, "Import Keys from File"), "tool=import-keys", L(30563, "Import pkey and pdkey from a text file (format: pkey:pdkey).")))

# Strings
STRINGS = {
    'na' : L(30579, "User is not available"),
    'last_status' : L(30580, "Last status: {0}"),
    'unknown_status' : L(30581, "Unknown status: {0}"),
    'not_live' : L(30582, "User is not live at the moment"),
    'not_found' : L(30583, "Account not found. It may have been deleted."),
    'deactivated' : L(30584, "This account is deactivated"),
    'disabled' : L(30585, "This account is disabled"),
}

def evaluate_request():
    """Evaluate what has been picked in Kodi"""
    
    if not sys.argv[2]:
        get_menu("main")
        return

    # URL decode the parameter
    param = urllib.parse.unquote(sys.argv[2])
    
    # Map parameters to functions
    param_map = {
        "sitecat=": get_menu,
        "favourites": get_favourites,
        "search": search_actor,
        "getProfile": get_profile_data,
        "fuzzy/": search_actor2,
        "tool=": handle_tool,
        "category": get_cams_by_category,
        "playactor=": play_actor,
        "getalbums=": get_albums,
        "getvideos=": get_videos,
        "getalbum=": get_album,
        "playurl=": play_url,
        "showpicture=": show_picture,
        "getpicture=": get_picture,
        "slideshow=": slideshow
    }

    # Find matching parameter and call corresponding function
    for key, func in param_map.items():
        if key in param:
            if key == "fuzzy/":
                func(param.split("fuzzy/")[1].split("?")[0])
                return
            if key == "sitecat=":
                func(re.findall(r'sitecat=(.*)', param)[0])
            elif key == "getProfile":
                func(re.findall(r'\?getProfile=(.*)', param)[0])
            elif key == "tool=":
                handle_tool(re.findall(r'\?tool=(.*)', param)[0])
            elif key == "playactor=":
                func(re.findall(r'\?playactor=(.*)', param)[0])
            elif key == "getalbums=":
                func(re.findall(r'\?getalbums=(.*)', param)[0])
            elif key == "getvideos=":
                func(re.findall(r'\?getvideos=(.*)', param)[0])
            elif key == "getalbum=":
                func(re.findall(r'\?getalbum=(.*)&', param)[0], re.findall(r'&id=(.*)', param)[0])
            elif key == "playurl=":
                func(re.findall(r'\?playurl=(.*)&', param)[0], re.findall(r'&title=(.*)', param)[0])
            elif key == "showpicture=":
                func(re.findall(r'\?showpicture=(.*)', param)[0])
            elif key == "getpicture=":
                func(re.findall(r'\?getpicture=(.*)', param)[0])
            elif key == "slideshow=":
                func(re.findall(r'\?slideshow=(.*)&', param)[0], re.findall(r'&id=(.*)', param)[0])
            else:
                func()
            return

    # If no matching parameter found
    xbmc.log(f"Unhandled parameter: {param}", level=xbmc.LOGERROR)

def handle_tool(tool):
    tool_map = {
        "fav-backup": sc19.tool_fav_backup,
        "fav-restore": sc19.tool_fav_restore,
        "thumbnails-delete": sc19.tool_thumbnails_delete,
        "fav-update": sc19.tool_fav_update,
        "import-keys": sc19.tool_import_keys
    }
    if tool in tool_map:
        tool_map[tool]()
    else:
        xbmc.log(f"Unhandled tool: {tool}", level=xbmc.LOGERROR)

def get_menu(param):
    """Decision tree. Shows main menu by default"""
    
    itemlist = SITE_MENU
    if param == "cats-f":
        itemlist = SITE_CATS_F
    elif param == "cats-m":
        itemlist = SITE_CATS_M
    elif param == "cats-c":
        itemlist = SITE_CATS_C
    elif param == "cats-t":
        itemlist = SITE_CATS_T
    elif param == "tools":
        itemlist = SITE_TOOLS
        
    # Build menu items
    items = []
    for item in itemlist:
        url = sys.argv[0] + '?' + item[1]
        li = xbmcgui.ListItem(item[0])
        vit = li.getVideoInfoTag()
        vit.setPlot(item[2])
        items.append((url, li, True))

    xbmcplugin.addDirectoryItems(PLUGIN_ID, items)
    xbmcplugin.endOfDirectory(PLUGIN_ID)

def get_profile_data(item):
    model_id, model_err = sc19.get_model_id_for_user(item)
    if not model_id:
        xbmcgui.Dialog().ok(L(30500, "Error"), model_err or L(30505, "Could not resolve user id for {0}").format(item))
        return
    data = sc19.get_data_from_page(API_ENDPOINT_MODEL_WITH_ID.format(model_id))
    data = json.loads(data)
    xbmc.log("AVATAR URL: " + data["user"]["user"]["avatarUrl"], 1)
    return data["user"]["user"]["avatarUrl"]

def get_favourites():
    """Get list of favourites from addon's db"""    
    
    # Clean Thumbnails before opening the list
    if DEL_THUMBS_ON_STARTUP:
        sc19.tool_thumbnails_delete_from_db()

    # Connect to favourites db
    db_con = sc19.connect_favourites_db()
    conn = db_con.cursor()
    # Explicitly select both columns so we keep user_id for later use
    conn.execute("SELECT user, user_id FROM favourites")
    res = []
    for row in conn.fetchall():
        username = row[0]
        user_id = row[1] if len(row) > 1 else None
        res.append((username, user_id))
    # Sort by username case-insensitive
    res.sort(key=lambda x: x[0].lower())

    # If no favourites found, notify the user and exit
    if not res:
        xbmcgui.Dialog().ok(L(30041, "Favourites"), L(30604, "No favourites available. Please add some first."))
        xbmcplugin.endOfDirectory(PLUGIN_ID, succeeded=False)
        xbmc.executebuiltin("Container.Update(%s)" % (sys.argv[0],))
        return

    # Settings
    fav_default_icon = ADDON.getSettingBool('fav_default_icon')
    fav_check_online_status = ADDON.getSettingBool('fav_check_online_status')

    # Progress bar
    prg = xbmcgui.DialogProgress()
    prg.create(L(30605, "Scanning favourites"), L(30606, "{0} from {1}").format(0, len(res)) ) 
    
    # Build kodi listitems for virtual directory
    items = []
    
    # Pre-fetch all user data in parallel
    user_data_dict = {}
    image_availability = {}
    
    if fav_check_online_status:
        # Fetch all user data in parallel
        prg.update(0, L(30607, "Fetching user data..."))
        usernames = [username for username, user_id in res]
        user_data_dict = sc19.fetch_user_data_parallel(usernames, API_ENDPOINT_MODEL_WITH_ID, MAX_WORKERS)
    else:
        # Check snapshot availability in parallel (existing behavior)
        timestamp = int(time())
        urls_to_check = []
        
        for username, user_id in res:
            if user_id:
                snap = "https://cdn.net/thumbs/{0}/{1}_webp".format(timestamp, user_id)
                urls_to_check.append((username, snap))
        
        if urls_to_check:
            prg.update(0, L(30608, "Checking snapshot availability..."))
            image_availability = sc19.check_images_parallel(urls_to_check, MAX_WORKERS)
    
    # Now build the list items with pre-fetched data
    n = 0
    chunk = 100/len(res)
    i = 0
    
    for item in res:
        username, user_id = item
        
        # Cancel scanning
        if prg.iscanceled():
            break
            
        n += 1
        i += chunk
        prg.update(int(i), L(30609, "Processing {0} from {1} ( {2} )").format(n, len(res), username))
        
        url = sys.argv[0] + '?playactor=' + username
        li = xbmcgui.ListItem(username)
        
        # expose user_id on the item for future use (if available)
        if user_id:
           li.setProperty('sc_user_id', str(user_id))
        vit = li.getVideoInfoTag()

        # Get JSON for model to load avatar, fanart and status
        try:
            if fav_check_online_status:
                # Use pre-fetched data
                data = user_data_dict.get(username)
                
                if data and "user" in data:
                    status = data["user"]["user"].get('status', 'unknown')
                    username_display = get_username_string_from_status(username, status)
                    
                    # Show avatar if not live
                    if not status == "public":
                        if fav_default_icon:
                            li.setArt({'icon': get_icon_from_status(status), 'fanart': data["user"]["user"]['previewUrl']})
                        else:
                            li.setArt({'icon': data["user"]["user"]["avatarUrl"], 'fanart': data["user"]["user"]['previewUrl']})
                    else:
                        snap = "https://img.doppiocdn.net/thumbs/{0}/{1}_webp".format(data["user"]["user"]['snapshotTimestamp'],data["user"]["user"]['id'])
                        li.setArt({'icon': snap, 'thumb': snap, 'fanart': data["user"]["user"]['previewUrl']})

                    # Tag info
                    plot = get_tag_string_for_plot(data["user"]["user"])
                    # Status
                    plot += L(30587, "Status: {0}").format(get_status_nice(status)) + "\n"
                    # Prices
                    plot += get_prices_string_for_plot(data["user"]["user"])
                    # Set plot
                    vit.setPlot(plot)
                else:
                    # Data fetch failed
                    username_display = username + " (n/a)"
                    vit.setPlot(L(30513, "Userdata cannot be retrieved at this point! This may be temporary. Check profile on website, if it still exists."))
            else:
                # Just list names (existing behavior)
                username_display = username
                timestamp = int(time())
                
                if user_id:
                    snap = "https://img.doppiocdn.net/thumbs/{0}/{1}_webp".format(timestamp, user_id)
                    # Use pre-checked result
                    if image_availability.get(username, False):
                        li.setArt({'icon': snap, 'thumb': snap, 'fanart': 'DefaultVideo.png'})
                    else:
                        # Use offline icon if snapshot doesn't exist
                        li.setArt({'icon': get_icon_from_status('off'), 'thumb': get_icon_from_status('off'), 'fanart': 'DefaultVideo.png'})
                else:
                    # No user_id available -> use default icon/thumb and fanart
                    li.setArt({'icon': 'DefaultVideo.png', 'thumb': 'DefaultVideo.png', 'fanart': 'DefaultVideo.png'})
                
        except Exception as e:
            # User data cannot be retrieved
            username_display = username + " (n/a)"
            vit.setPlot(L(30513, "Userdata cannot be retrieved at this point! This may be temporary. Check profile on website, if it still exists."))
            
        li.setLabel(username_display)
        # Set title
        vit.setTitle(username_display)
        # Clear playcount for directory items
        vit.setPlaycount(0)
        # Context menu        
        li.addContextMenuItems(get_ctx_for_cam_item(username, True), True)
        # Append to list
        items.append((url, li, False))

    # Put items to virtual directory listing and set sortings
    xbmcplugin.setContent(int(sys.argv[1]), 'videos')
    xbmcplugin.addSortMethod(int(sys.argv[1]), xbmcplugin.SORT_METHOD_LABEL)
    xbmcplugin.addDirectoryItems(PLUGIN_ID, items)
    xbmcplugin.endOfDirectory(PLUGIN_ID)
    # Close DB connection
    try:
        db_con.close()
    except Exception:
        pass

def get_cams_by_category():
    """List available cams by category"""

    # Filter category
    cat = sys.argv[2].replace("%2f", "/")
    cat = cat.replace("?category/", "")

    # Default parameters
    limit = LIST_LIMIT
    sortBy = SORT_BY_STD
    primaryTag = PRIMARY_TAG
    filterGroupTags = ""
    offset = 0
    
    # Filter paramters
    paras = cat.split("/")
    
    if len(paras) == 1:
        primaryTag = paras[0]
    if len(paras) == 2:
        primaryTag = paras[0]
        filterGroupTags = paras[1]
    if len(paras) == 3:
        primaryTag = paras[0]
        filterGroupTags = paras[1]
        offset = int(paras[2])

    url = API_ENDPOINT_MODELS_FILTER.format(limit, offset, primaryTag, filterGroupTags, sortBy)
    xbmc.log("URL: " + url, 1)

    try:
        data = sc19.get_data_from_page(url)
        cams = json.loads(data)
        
        # result for category has a filteredCount value
        if "filteredCount" in cams:
            filteredCount = cams['filteredCount']
            totalCount = cams['filteredCount']
        # search results have totalCount value only
        else:
            filteredCount = cams['totalCount']
            totalCount = cams['totalCount']

        # Build kodi list items for virtual directory
        items = get_cam_infos_as_items(cams)

        # Pagination
        newOffset = offset + LIST_LIMIT
        if newOffset < filteredCount:
            nextpageurl = "category/" + primaryTag + "/" + filterGroupTags + "/" + str(newOffset)
            if newOffset+LIST_LIMIT > totalCount:
                li = xbmcgui.ListItem(L(30600, "Next ({0} to {1})").format(newOffset+1, totalCount))
            else:
                li = xbmcgui.ListItem(L(30600, "Next ({0} to {1})").format(newOffset+1, newOffset+LIST_LIMIT))
                
            vit = li.getVideoInfoTag()
            
            # Context menu
            commands = []
            commands.append((L(30602, "Back first page"),"Container.Update(%s?%s, replace)" % ( sys.argv[0],  "category/" + primaryTag + "/" + filterGroupTags)))
            commands.append((L(30603, "Back main menu"),"Container.Update(%s, replace)" % ( sys.argv[0])))
            li.addContextMenuItems(commands, False)
            
            li.setArt({'icon': 'DefaultFolder.png', 'thumb': 'DefaultFolder.png'})
            vit.setSortTitle(str(999).zfill(2) + " - " + "Next Page")
            vit.setPlaycount(-1)
            vit.setPlot(L(30601, "Total cams: {0}").format(filteredCount))
            xbmc.log("NEXT PAGE URL: " + sys.argv[0] + '?'+nextpageurl, 1)
            items.append((sys.argv[0] + '?'+nextpageurl, li, True))
            
        # Put items to virtual directory listing and set sortings
        put_virtual_directoy_listing(items)
        return
    except:
        xbmcgui.Dialog().ok(L(30500, "Error"), L(30511, "Error filtering cams."))
        return

def put_virtual_directoy_listing(items):
    """Put items to virtual directory listing and set sortings"""
    xbmcplugin.setContent(PLUGIN_ID, 'videos')
    xbmcplugin.addSortMethod(PLUGIN_ID, xbmcplugin.SORT_METHOD_VIDEO_SORT_TITLE)
    xbmcplugin.addSortMethod(PLUGIN_ID, xbmcplugin.SORT_METHOD_PLAYCOUNT, "Viewers")
    xbmcplugin.addSortMethod(PLUGIN_ID, xbmcplugin.SORT_METHOD_LABEL)
    xbmcplugin.addDirectoryItems(PLUGIN_ID, items)
    xbmcplugin.endOfDirectory(PLUGIN_ID)

def get_viewers_count(actor, model_id=None):
    try:
        # Callers that already resolved the id pass it in to save a request
        if not model_id:
            model_id = sc19.get_model_id_for_user(actor)[0]
            if not model_id:
                return 0
        url = API_ENDPOINT_MEMBERS_WITH_ID.format(model_id)
        data = sc19.get_data_from_page(url)
        data = json.loads(data)
        viewers = data["guests"] + data["spies"] + data["invisibles"] + data["greens"] + data["golds"] + data["regulars"]
        return viewers
    except:
        return 0

def get_albums(actor):
    #xbmcgui.Dialog().ok("GET ALBUMS", "Get albums for: " + actor)
    # accessMode: friends|free|fanClub|paid
    # Get setting to show free plus restricted items
    show_all = ADDON.getSettingBool('ctx_show_all_albums')
    
    try:
        model_id, model_err = sc19.get_model_id_for_user(actor)
        if not model_id:
            xbmcgui.Dialog().ok(L(30610, "Profile albums"), model_err or L(30505, "Could not resolve user id for {0}").format(actor))
            return
        data = sc19.get_data_from_page(API_ENDPOINT_ALBUMS_WITH_ID.format(model_id))
        data = json.loads(data)
        data = data['albums']
        #xbmc.log(str(data), 1)
        
        # Just show directory if there is something to show
        if len(data) == 0:
            xbmcgui.Dialog().ok(L(30610, "Profile albums"), L(30612, "There are no albums available for this profile"))
            return
        if not show_all:
            no_freeitems = True
            for item in data:
                if item['accessMode'] == 'free':
                    no_freeitems = False
            if no_freeitems:
                xbmcgui.Dialog().ok(L(30610, "Profile albums"), L(30613, "There are no free albums available for this profile"))
                return
        
        # Parse items and build kodi listitems for virtual directory
        items = []
        for item in data:
            url = sys.argv[0] + '?getalbum=' + actor + "&id=" + str(item['id'])
            li = xbmcgui.ListItem(str(item['id']))
            vit = li.getVideoInfoTag()
            vit.setPlot(L(30620, "Photos: {0}").format(item['photosCount']))

            if show_all:
                if not item['accessMode'] == 'free':
                    li.setArt({'icon': item['previewMicro'], 'thumb' : item['previewMicro']})
                    if item['accessMode'] == 'paid':
                        li.setLabel(L(30622, "{0} ({1} tks)").format(item['name'], item['cost']))
                    if item['accessMode'] == 'friends':
                        li.setLabel(L(30623, "{0} (friends)").format(item['name']))
                    if item['accessMode'] == 'fanClub':
                        li.setLabel(L(30624, "{0} (fan club)").format(item['name']))
                    if item['accessMode'] == 'verified':
                        li.setLabel(L(30625, "{0} (verified)").format(item['name']))
                    items.append((url, li, True))
                    
                else:        
                    li.setLabel(item['name'])
                    li.setArt({'icon': item['preview'], 'fanart' : item['preview'], 'thumb' : item['preview']})
                    # Context menu
                    #commands = []
                    #commands.append(('Slideshow',"Container.Update(%s?%s)" % ( sys.argv[0],  "slideshow=" + actor + "&id=" + str(str(item['id'])))))
                    #li.addContextMenuItems(commands, False)
                    items.append((url, li, True))
            else:
                if item['accessMode'] == 'free':
                    li.setLabel(item['name'])
                    li.setArt({'icon': item['preview'], 'fanart' : item['preview'], 'thumb' : item['preview']})
                    items.append((url, li, True))
                    
        
        xbmcplugin.setContent(int(sys.argv[1]), 'images')
        xbmcplugin.addDirectoryItems(PLUGIN_ID, items)
        xbmcplugin.endOfDirectory(PLUGIN_ID)        
        
        #xbmcgui.Dialog().ok("Info", "Number of items: " + str(albums))
        
    except:
        xbmcgui.Dialog().ok(L(30500, "Error"), L(30616, "Error filtering albums."))
        
        return
            
def get_album(actor, id):
    try:
        model_id, model_err = sc19.get_model_id_for_user(actor)
        if not model_id:
            xbmcgui.Dialog().ok(L(30500, "Error"), model_err or L(30505, "Could not resolve user id for {0}").format(actor))
            return
        data = sc19.get_data_from_page(API_ENDPOINT_ALBUM_WITH_ID.format(model_id,id))
        data = json.loads(data)

        data = data['photos']
        
        if len(data) == 0:
            xbmcgui.Dialog().ok(L(30508, "No photos"), L(30509, "Album contains no photos to display."))
        else:
            items = []
            i = 1
            for item in data:
                li = xbmcgui.ListItem(str(item['id']))
                li.setLabel(L(30621, "Photo {0}").format(str(i).zfill(2)))
                i += 1
                if not "url" in item:
                    li.setArt({'icon': item['urlThumbMicro'], 'thumb': item['urlThumbMicro']})
                    url = sys.argv[0] + '?showpicture=' + item['urlThumbMicro']
                else:
                    li.setArt({'icon': item['urlThumb'], 'thumb': item['urlThumb']})
                    url = sys.argv[0] + '?showpicture=' + item['url']
                li.setInfo(type='pictures', infoLabels={"title": L(30621, "Photo {0}").format(str(i).zfill(2)), "picturepath": item['url']})
                #li.setProperty("IsPlayable", "true")
                #items.append((url, li, True))
                #items.append((url, li, False))
                xbmcplugin.addDirectoryItem(int(sys.argv[1]), url, li)
            xbmcplugin.setContent(int(sys.argv[1]), 'images')
            #xbmcplugin.addDirectoryItems(PLUGIN_ID, items)
            xbmcplugin.endOfDirectory(PLUGIN_ID)
    except:
        xbmcgui.Dialog().ok(L(30500, "Error"), L(30510, "Error getting album."))

def get_videos(actor):
    # accessMode: friends|free|fanClub|paid|verified
    # Get setting to show free plus restricted items
    show_all = ADDON.getSettingBool('ctx_show_all_videos')
    
    try:
        model_id, model_err = sc19.get_model_id_for_user(actor)
        if not model_id:
            xbmcgui.Dialog().ok(L(30611, "Profile videos"), model_err or L(30505, "Could not resolve user id for {0}").format(actor))
            return
        data = sc19.get_data_from_page(API_ENDPOINT_VIDEOS_WITH_ID.format(model_id))
        data = json.loads(data)
        data = data['videos']
        
        # Just show directory if there is something to show
        if len(data) == 0:
            xbmcgui.Dialog().ok(L(30611, "Profile videos"), L(30614, "There are no videos available for this profile"))
            return
        if not show_all:
            no_freeitems = True
            for item in data:
                if item['accessMode'] == 'free':
                    no_freeitems = False
            if no_freeitems:
                xbmcgui.Dialog().ok(L(30611, "Profile videos"), L(30615, "There are no free videos available for this profile"))
                return
                    
        # Parse items and build kodi listitems for virtual directory
        items = []
        for item in data:
            #url = sys.argv[0] + '?getalbum=' + actor + "&id=" + str(item['id'])
            li = xbmcgui.ListItem(str(item['id']))
            vit = li.getVideoInfoTag()
            
            li.setArt({'icon': item['coverUrl'], 'thumb': item['coverUrl']})
            
            if show_all:
                if not item['accessMode'] == 'free':
                    
                    if item['accessMode'] == 'paid':
                        li.setLabel(L(30622, "{0} ({1} tks)").format(item['title'], item['cost']))
                    if item['accessMode'] == 'friends':
                        li.setLabel(L(30623, "{0} (friends)").format(item['title']))
                    if item['accessMode'] == 'fanClub':
                        li.setLabel(L(30624, "{0} (fan club)").format(item['title']))
                    if item['accessMode'] == 'verified':
                        li.setLabel(L(30625, "{0} (verified)").format(item['title']))
                        
                    vit.setDuration(item['duration'])
                    vit.setPlot(L(30618, "Restricted video: This is just a (shorter) trailer in lower quality."))
                    li.addContextMenuItems(get_ctx_for_video_item(model_id, actor, item['id'], True))
                    url = sys.argv[0] + '?playurl=' + item['trailerUrl']  + "&title=" + actor + " - " + item['title']
                    items.append((url, li, False))

                else:
                    li.setLabel(item['title'])
                    vit.setDuration(item['duration'])
                    li.addContextMenuItems(get_ctx_for_video_item(model_id, actor, item['id'], False))
                    url = sys.argv[0] + '?playurl=' + item['videoUrl']  + "&title=" + actor + " - " + item['title']
                    items.append((url, li, False))
                
            else:
                if item['accessMode'] == 'free':
                    li.setLabel(item['title'])
                    vit.setPlot(L(30626, "Duration in seconds: {0}").format(item['duration']))
                    li.addContextMenuItems(get_ctx_for_video_item(model_id, actor, item['id'], False))
                    # The title part is mandatory, evaluate_request() always expects it
                    url = sys.argv[0] + '?playurl=' + item['videoUrl']  + "&title=" + actor + " - " + item['title']
                    items.append((url, li, False))
        
        xbmcplugin.setContent(int(sys.argv[1]), 'videos')
        xbmcplugin.addDirectoryItems(PLUGIN_ID, items)
        xbmcplugin.endOfDirectory(PLUGIN_ID) 
    except:
        xbmcgui.Dialog().ok(L(30500, "Error"), L(30617, "Error filtering videos."))
        return
    
def play_url(url, title):
    xbmc.log("PLAY URL: " + url, 1)
    li = xbmcgui.ListItem(L(30627, "Profile Video"))
    vit = li.getVideoInfoTag()
    
    vit.setTitle(title)
    vit.setPlot(title)
    vit.setGenres([L(30627, "Profile Video")])
    li.setLabel(title)
    
    # Get stream player setting
    stream_player = xbmcaddon.Addon().getSetting('stream_player')
    # Set inputstream addon based on setting
    if stream_player == "0":
        xbmc.log(ADDON_SHORTNAME + ": " + "Using default stream player", 1)
    elif stream_player == "1":
        li.setProperty('inputstream', 'inputstream.ffmpegdirect')
        xbmc.log(ADDON_SHORTNAME + ": " + "Using InputStream FFmpegDirect", 1)
    elif stream_player == "2":
        li.setProperty('inputstream', 'inputstream.adaptive')
        li.setProperty('inputstream.adaptive.manifest_type', 'hls')
        xbmc.log(ADDON_SHORTNAME + ": " + "Using InputStream Adaptive", 1)

    xbmc.Player().play(url,li)
    
def show_picture(url):
    xbmc.executebuiltin('ShowPicture(%s)'%(url))

def slideshow2(actor, id):
    #xbmcgui.Dialog().ok("Slideshow", "Actor: " + actor + " Id: " + str(id))
    try:
        model_id, model_err = sc19.get_model_id_for_user(actor)
        if not model_id:
            xbmcgui.Dialog().ok(L(30500, "Error"), model_err or L(30505, "Could not resolve user id for {0}").format(actor))
            return
        data = sc19.get_data_from_page(API_ENDPOINT_ALBUM_WITH_ID.format(model_id,id))
        data = json.loads(data)

        data = data['photos']

        if len(data) == 0:
            xbmcgui.Dialog().ok(L(30508, "No photos"), L(30509, "Album contains no photos to display."))
        else:
            items = []
            urls = []
            i = 1
            for item in data:
                li = xbmcgui.ListItem(str(item['id']))
                #li.setLabel(str(item['id']))
                li.setLabel(L(30621, "Photo {0}").format(str(i).zfill(2)))
                i += 1
                if not "url" in item:
                    li.setArt({'icon': item['urlThumbMicro']})
                    url = sys.argv[0] + '?showpicture=' + item['urlThumbMicro']
                else:
                    li.setArt({'icon': item['urlThumb'], 'thumb': item['urlThumb']})
                    url = sys.argv[0] + '?showpicture=' + item['url']
                    urls.append(sys.argv[0] + '?showpicture=' + item['url'])
                    li.setArt({'fanart' : str(item['urlThumb'])})
                items.append((url, li, False))
            xbmcplugin.setContent(int(sys.argv[1]), 'files')
            xbmcplugin.addDirectoryItems(PLUGIN_ID, items, i)
            xbmc.executebuiltin('SlideShow('+ "" + ', pause)')
    except:
        xbmcgui.Dialog().ok(L(30500, "Error"), L(30510, "Error getting album."))    

def slideshow(actor, id):
    xbmc.executebuiltin('Dialog.Close(busydialog)')
    xbmc.executebuiltin("ActivateWindow(Pictures,"+ sys.argv[0] + '?getalbum=' + actor + "&id=" + id +")")

def get_picture(url):
    data = sc19.get_data_from_page(url)
    return data

def play_actor(actor, genre="Stripchat"):
    """Get playlist for actor/username and add m3u8 to kodi's playlist"""
    
    global _proxy_instance
    
    # Try to play actor
    try:
        # Resolve model id first, the username endpoint is no longer served
        model_id, model_err = sc19.get_model_id_for_user(actor)
        if not model_id:
            xbmcgui.Dialog().ok(L(30500, "Error"), model_err or L(30512, "Could not retrieve data for this user. Temporarily not available or may not exist anymore."))
            xbmc.executebuiltin('Dialog.Close(busydialog)')
            return

        # Fetch and store HTML
        url = API_ENDPOINT_MODEL_WITH_ID.format(model_id)
        data = sc19.get_data_from_page(url)
        data = json.loads(data)

        if not data or "user" not in data:
            xbmcgui.Dialog().ok(L(30500, "Error"), L(30512, "Could not retrieve data for this user. Temporarily not available or may not exist anymore."))
            return
        
        # Check for deactivated account
        if not data["cam"]:
            xbmcgui.Dialog().ok(L(30502, "Info"), STRINGS['disabled'])
            return
        
        bio = ""
        
        img = data["user"]["user"]["avatarUrl"]
        if not data["cam"]["topic"] == "":
            bio = L(30630, "Topic: {0}").format(data["cam"]["topic"]) + "\n"

        status = data["user"]["user"].get("status", "unknown")
        isLive = data["user"]["user"]["isLive"]
            
        # Not live (public)
        if isLive == False:
            statusts = data["user"]["user"]["statusChangedAt"]
            xbmcgui.Dialog().ok(STRINGS['not_live'], L(30586, "Status: {0}\nLast broadcast: {1}").format(USER_STATES_NICE["off"], sc19.format_timestamp_relative(statusts)))
            xbmc.executebuiltin('Dialog.Close(busydialog)')
            return
        # All other states
        if not status == "public":
            if status in USER_STATES_NICE:
                xbmcgui.Dialog().ok(STRINGS['na'], STRINGS['last_status'].format(get_status_nice(status)))
            else:
                xbmcgui.Dialog().ok(STRINGS['na'], STRINGS['unknown_status'].format(status))
            xbmc.executebuiltin('Dialog.Close(busydialog)')
            return
        
        # Check proxy settings
        use_external_proxy = ADDON.getSettingBool('use_external_proxy')
        if use_external_proxy:
            external_ip = ADDON.getSetting('external_proxy_ip')
            external_port = ADDON.getSettingInt('external_proxy_port')
            if not external_ip:
                xbmcgui.Dialog().ok(L(30750, "Proxy Error"), L(30751, "External proxy IP is not set."))
                xbmc.executebuiltin('Dialog.Close(busydialog)')
                return
            pl = f"http://{external_ip}:{external_port}/{actor}"
            xbmc.log(ADDON_SHORTNAME + ": Using external proxy: " + pl, 1)
        else:
            # Always use internal proxy
            proxy_port = ADDON.getSettingInt('proxy_port') or 8099
            xbmc.log(ADDON_SHORTNAME + ": Proxy port: " + str(proxy_port), 1)
            
            # Check if port is already in use (proxy running)
            if not is_port_in_use(proxy_port):
                try:
                    xbmc.log(ADDON_SHORTNAME + ": Starting proxy", 1)
                    _proxy_instance = proxy_module.get_proxy(port=proxy_port)
                    xbmc.log(ADDON_SHORTNAME + ": Proxy started successfully", 1)
                except Exception as e:
                    xbmc.log(ADDON_SHORTNAME + ": Failed to start proxy: " + str(e), xbmc.LOGERROR)
                    xbmcgui.Dialog().ok(L(30750, "Proxy Error"), L(30752, "Failed to start proxy. Cannot play stream.\nError: {0}").format(str(e)))
                    xbmc.executebuiltin('Dialog.Close(busydialog)')
                    return
            else:
                xbmc.log(ADDON_SHORTNAME + ": Proxy already running on port " + str(proxy_port) + ", reusing it", 1)
            
            # Use proxy URL
            pl = f"http://127.0.0.1:{proxy_port}/{actor}"
            xbmc.log(ADDON_SHORTNAME + ": Constructed URL: " + pl, 1)

        # Bio stats
        if not data["cam"]["goal"] == None:
            bio += L(30631, "Goal: {0}").format(data["cam"]["goal"]["description"]) + " [" + str(data["cam"]["goal"]["spent"]) + "/" + str(data["cam"]["goal"]["goal"]) + "]\n"

        name_to_use = data["user"]["user"]["name"] if data["user"]["user"]["name"] else data["user"]["user"]["username"]
        bio += L(30632, "Name: {0}").format(name_to_use) + "\n"
        viewers = get_viewers_count(actor, model_id)
        bio += L(30633, "Viewers: {0}").format(viewers) + "\n"
        bio += get_prices_string_for_plot(data["user"]["user"]) + "\n"
        if not data["user"]["user"]["description"] == "":
            bio += L(30634, "Description: {0}").format(data["user"]["user"]["description"]) + "\n"

        # Build kodi listitem for playlist
        li = xbmcgui.ListItem(actor)
        vit = li.getVideoInfoTag()
        vit.setGenres([genre])
        vit.setPlot(bio)
        li.setArt({'icon': img, 'thumb': img})

        li.setMimeType('application/vnd.apple.mpegurl')
        
        # Get stream player setting
        stream_player = xbmcaddon.Addon().getSetting('stream_player')
        # Set inputstream addon based on setting
        if stream_player == "0":
            xbmc.log(ADDON_SHORTNAME + ": " + "Using default stream player", 1)
        elif stream_player == "1":
            li.setProperty('inputstream', 'inputstream.ffmpegdirect')
            li.setProperty('inputstream.ffmpegdirect.is_realtime_stream', 'true')
            if ADDON.getSettingBool('use_ffmpeg_timeshift'):
                li.setProperty('inputstream.ffmpegdirect.stream_mode', 'timeshift')
            xbmc.log(ADDON_SHORTNAME + ": " + "Using InputStream FFmpegDirect", 1)
        elif stream_player == "2":
            li.setProperty('inputstream', 'inputstream.adaptive')
            li.setProperty('inputstream.adaptive.manifest_type', 'hls')
            li.setContentLookup(False)
            xbmc.log(ADDON_SHORTNAME + ": " + "Using InputStream Adaptive", 1)

        # Play stream
        xbmc.Player().play(pl, li)
        xbmc.executebuiltin('Dialog.Close(busydialog)')
        xbmcplugin.setResolvedUrl(PLUGIN_ID, True, li)
        return
    
    except Exception as e:
        xbmc.log(ADDON_SHORTNAME + ": Exception in play_actor: " + str(e), xbmc.LOGERROR)
        xbmcgui.Dialog().notification(L(30500, "Error"), L(30501, "Something went wrong: {0}").format(str(e)), "", 3000, False)
        xbmc.executebuiltin('Dialog.Close(busydialog)')
        return 

def search_actor():
    """Search for actor/username and list item if username exists"""

    s = xbmcgui.Dialog().input(L(30628, "Search for exact username"))
    if s == '':
        xbmcplugin.endOfDirectory(int(sys.argv[1]), succeeded=False)
    else:
        data = {}
        # Resolve model id first, a failed lookup means the username does not exist
        model_id, model_err = sc19.get_model_id_for_user(s)
        if not model_id:
            xbmcgui.Dialog().ok(L(30506, "Nothing found"), model_err or L(30507, "Username does not exist. Please try again."))
            return

        # Prepare request
        url = API_ENDPOINT_MODEL_WITH_ID.format(model_id)
        try:
            data = sc19.get_data_from_page(url)
            data = json.loads(data)

        except urllib.error.HTTPError as e:
            xbmcgui.Dialog().ok(L(30506, "Nothing found"), L(30507, "Username does not exist. Please try again."))
            return

        status = "off"

        # Grab search result
        try:
            # At this point we can be sure the username exists, otherwise: execept part
            try:
                # Try to extract the playlist. Only exists if user is online and not in private
                status = data["user"]["user"]["status"]
            except:
                # User is offline
                pass

            # Build kodi listem for virtual directory
            li = xbmcgui.ListItem(s)
            vit = li.getVideoInfoTag()

            # Context menu
            commands = []
            commands.append(('[COLOR orange]' + ADDON_SHORTNAME + ' - ' + L(30640, "Add as favourite") + ' [/COLOR]','RunScript(' + ADDON_NAME + ', ' + str(sys.argv[1]) + ', ctx_add_favourite, ' + s + ')'))
            commands.append((L(30643, "Show profile albums"),"Container.Update(%s?%s)" % ( sys.argv[0],  "getalbums=" + s)))
            commands.append((L(30644, "Show profile videos"),"Container.Update(%s?%s)" % ( sys.argv[0],  "getvideos=" + s)))
            li.addContextMenuItems(commands, True)

            # Regex bio stats
            # Bio stats
            bio = ""
            if "goal" in data["cam"] and not data["cam"]["goal"] == None:
                bio += L(30631, "Goal: {0}").format(data["cam"]["goal"]["description"]) + " [" + str(data["cam"]["goal"]["spent"]) + "/" + str(data["cam"]["goal"]["goal"]) + "]\n"
            
            if not data["user"]["user"]["name"] == "":
                bio += L(30632, "Name: {0}").format(data["user"]["user"]["name"]) + "\n"
            viewers = get_viewers_count(s, model_id)
            bio += L(30633, "Viewers: {0}").format(viewers) + "\n"
            if not data["user"]["user"]["description"] == "":
                bio += L(30634, "Description: {0}").format(data["user"]["user"]["description"]) + "\n"

            if status=="public":
                # Regex thumbnail
                img = data["user"]["user"]["avatarUrl"]
                
                # Regex topic
                topic = data["cam"]["topic"]
                
                vit.setPlot(topic + "\n\n" + bio)
                vit.setGenres(["Stripchat"])
                
                li.setLabel(s)
            else:
                # Prepare default thumbnail
                img = data["user"]["user"]["avatarUrl"]
                
                vit.setPlot(bio)
                if status=="private":    
                    li.setLabel(s + " (pvt)")  # check-strings: ignore (status code)
                if status=="p2p":    
                    li.setLabel(s + " (p2p)")  # check-strings: ignore (status code)
                if status=="virtualPrivate":    
                    li.setLabel(s + " (vPvt)")  # check-strings: ignore (status code)
                if status=="groupShow":
                    li.setLabel(s + " (group)")  # check-strings: ignore (status code)
                if status=="p2pVoice":    
                    li.setLabel(s + " (p2pV)")  # check-strings: ignore (status code)
                if status=="off":
                    li.setLabel(s + " (off)")  # check-strings: ignore (status code)
                if status=="idle":
                    li.setLabel(s + " (idle)")  # check-strings: ignore (status code)

            # Set thumbnail and fanart
            li.setArt({'icon': img, 'thumb': img, 'fanart' : data["user"]["user"]["previewUrl"]})

            # Clear playcount for directory items
            vit.setPlaycount(0)
            
            url = sys.argv[0] + '?playactor=' + s
            xbmcplugin.setContent(int(sys.argv[1]), 'videos')
            xbmcplugin.addDirectoryItems(PLUGIN_ID, [(url, li, False)])
            xbmcplugin.endOfDirectory(PLUGIN_ID)

        # Actor does not exist, we got an HTTP 404 error
        except urllib.error.HTTPError as e:
            xbmcgui.Dialog().ok(str(e), L(30507, "Username does not exist. Please try again."))



def search_actor2(primaryTag=None):
    """Fuzzy search for cams and list items if username exists"""
    
    s = xbmcgui.Dialog().input(L(30629, "Search for username"))
    if s == '':
        xbmcplugin.endOfDirectory(int(sys.argv[1]), succeeded=False)
        return

    url = API_ENDPOINT_SEARCH.format(s, primaryTag if primaryTag else "girls")
    xbmc.log(f"Search URL: {url}", 1)
    
    try:
        data = sc19.get_data_from_page(url)
        cams = json.loads(data)
        xbmc.log("CAMS: " + str(len(cams['models'])),1)
        
        if len(cams['models']) == 0:
            xbmcgui.Dialog().ok(L(30506, "Nothing found"), L(30619, "No cams for this search term."))
            return
        
        # Build kodi list items for virtual directory
        items = get_cam_infos_as_items(cams)
        # Put items to virtual directory listing and set sortings
        put_virtual_directoy_listing(items)
        return
    except:
        xbmcgui.Dialog().ok(L(30500, "Error"), L(30511, "Error filtering cams."))
        return
    
def get_cam_infos_from_favourites(usernames):
    return    

def get_status_nice(status):
    # Tolerate statuses the site may introduce that we do not know yet
    if status in USER_STATES_NICE:
        return USER_STATES_NICE[status]
    return USER_STATES_NICE['unknown'] + " (" + str(status) + ")"

def get_status_short(status):
    # Short form for item labels. Statuses we do not know yet keep their raw
    # value from the JSON data, just trimmed to stay short
    if status in USER_STATES:
        return USER_STATES[status]
    return str(status)[:6]

def get_username_string_from_status(username, status):
    short = get_status_short(status)
    # Public has no short form, the plain username is the label
    if short == "":
        return username
    return username + " (" + short + ")"

def get_tag_string_for_plot(item):
    tags = []
    s = L(30635, "Tags:") + " "
    if item.get('isNew', False):
        tags.append("NEW")
    if item.get('isHd', False) == True:
        tags.append("HD")
    if item.get('isVr', False) == True:
        tags.append("VR")
    if len(tags) == 0:
        return ""
    else:
        tags = str(tags).replace("'", "") + "\n"
        s += tags
        return s

def get_prices_string_for_plot(item):
    s = L(30636, "Token price:") + " "
    s2 = L(30637, "not set")
    if item.get('doPrivate', False) and item.get('privateRate') is not None:
        s += str(item['privateRate']) + " (Pvt) "
        s2 = ""
    if item.get('doP2p', False) and item.get('p2pRate') is not None:
        s += str(item['p2pRate']) + " (P2P) "
        s2 = ""
    if item.get('doSpy', False) and item.get('spyRate') is not None:
        s += str(item['spyRate']) + " (Spy)"
        s2 = ""
    return s + s2

def get_cam_infos_as_items(cams):
    # Clean Thumbnails before opening the list
    if DEL_THUMBS_ON_STARTUP:
        sc19.tool_thumbnails_delete_from_db()
        
    # Build kodi list items for virtual directory
    items = []
    id = 0
    
    for item in cams['models']:
        status = item.get('status', 'unknown')
        if not status == "offfff":
            username = item['username']
            
            icon = "https://img.doppiocdn.net/thumbs/{0}/{1}_webp".format(item['snapshotTimestamp'],item['id'])
            url = sys.argv[0] + '?playactor=' + username
            li = xbmcgui.ListItem(username)
            vit = li.getVideoInfoTag()
            username_display = get_username_string_from_status(username, status)
            li.setLabel(username_display)
            # previewUrlThumbBig is not available in JSON anymore, use previewUrlThumbSmall instead
            # avaiable: thumb-small, thumb-big, full
            fanart_url = item['previewUrlThumbSmall'].replace('-thumb-small', '-full')
            li.setArt({'icon': icon, 'thumb': icon, 'fanart': fanart_url})
            vit.setSortTitle(str(id).zfill(2) + " - " + username)
            id = id + 1
            # Tag info
            plot = get_tag_string_for_plot(item)
            # Status
            plot += L(30587, "Status: {0}").format(get_status_nice(status)) + "\n"
            # Prices
            plot += get_prices_string_for_plot(item)
            # Set plot
            vit.setPlot(plot)
            # Set title
            vit.setTitle(username_display)
            # Clear playcount for directory items
            vit.setPlaycount(0)
            # Context menu
            li.addContextMenuItems(get_ctx_for_cam_item(username), True)
            items.append((url, li, False))
    return items

def get_ctx_for_cam_item(username, remove=False):
    # Context menu
    commands = []
    # Favourites
    if remove:
        commands.append(('[COLOR orange]' + ADDON_SHORTNAME + ' - ' + L(30641, "Remove favourite") + ' [/COLOR]','RunScript(' + ADDON_NAME + ', ' + str(sys.argv[1]) + ', ctx_remove_favourite, ' + username + ')'))
    else:
        commands.append(('[COLOR orange]' + ADDON_SHORTNAME + ' - ' + L(30640, "Add as favourite") + ' [/COLOR]','RunScript(' + ADDON_NAME + ', ' + str(sys.argv[1]) + ', ctx_add_favourite, ' + username + ')'))
    commands.append(('[COLOR orange]' + ADDON_SHORTNAME + ' - ' + L(30642, "Refresh thumbnails") + ' [/COLOR]','RunScript(' + ADDON_NAME + ', ' + str(sys.argv[1]) + ', ctx_thumbnails_delete)'))
    # Profile info
    commands.append((L(30643, "Show profile albums"),"Container.Update(%s?%s)" % ( sys.argv[0],  "getalbums=" + username)))
    commands.append((L(30644, "Show profile videos"),"Container.Update(%s?%s)" % ( sys.argv[0],  "getvideos=" + username)))
    return commands

def get_ctx_for_video_item(model_id, username, video_id, is_trailer=False):
    """Context menu for a profile video item."""
    quote = lambda value: urllib.parse.quote(str(value), safe='')
    label = ('[COLOR orange]' + ADDON_SHORTNAME +
             (' - ' + (L(30645, "Download trailer") if is_trailer else L(30646, "Download video")) + ' [/COLOR]'))
    action = ('RunScript(' + ADDON_NAME + ', ' + str(sys.argv[1]) + ', ctx_download_video, '
              + quote(model_id) + ', ' + quote(username) + ', ' + quote(video_id) + ', '
              + ('trailer' if is_trailer else 'video') + ')')
    return [(label, action)]

def get_icon_from_status(status):
    icon = "DefaultVideo.png"
    if status == "private":
        icon = ART_FOLDER + 'icon-pvt.png'
    elif status == "p2p":
        icon = ART_FOLDER + 'icon-p2p.png'
    elif status == "virtualPrivate":
        icon = ART_FOLDER + 'icon-pvt.png'
    elif status == "groupShow":
        icon = ART_FOLDER + 'icon-grp.png'
    elif status == "p2pVoice":
        icon = ART_FOLDER + 'icon-p2p.png'
    elif status == "idle":
         icon = ART_FOLDER + 'icon-idle.png'
    elif status == "off":
        icon = ART_FOLDER + 'icon-off.png' 
    return icon

def is_port_in_use(port):
    """Check if a port is in use by attempting to connect to it."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)  # Short timeout to avoid hanging
            result = s.connect_ex(('127.0.0.1', port))
            return result == 0  # 0 means connection successful (port in use)
    except Exception as e:
        xbmc.log(f"{ADDON_SHORTNAME}: Error checking port {port}: {str(e)}", xbmc.LOGERROR)
        return False  # Assume not in use if check fails

if __name__ == "__main__":
    evaluate_request()
