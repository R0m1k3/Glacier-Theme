#!/usr/bin/env python3
"""Writes test/pages/main-ud.html: the Unassigned Devices block of the Main page (plugin
github.com/unraid/unassigned.devices 2026.10.12, UnassignedDevices.page and the rows built by
include/UnassignedDevices.php), French webGUI, as on Michael's server: two SSDs (one with a
partition that cannot be mounted, one btrfs), a mounted USB disk with its usage bars, no remote
share, seven historical devices. Above it, an "Array Devices" table as the theme draws it, to
compare. The page carries UD's own stylesheets (unassigned.css, then style-white.css, or
style-black.css for the dark render) where UD puts them: in the page body, after the theme's.

    python3 test/tools/ud-main.py /path/to/usr/local/emhttp/plugins/unassigned.devices
"""
import base64
import re
import sys
from pathlib import Path

ud = Path(sys.argv[1])


def scoped(css, theme):
    """UD loads style-white.css or style-black.css: scope each to the matching Theme-- class."""
    return re.sub(r'(^|\})\s*([^{}@]+)\{', lambda m: f"{m.group(1)}\n.Theme--{theme} {m.group(2).strip()}{{", css)


css = (ud / 'assets/unassigned.css').read_text()
css += scoped((ud / 'assets/style-white.css').read_text(), 'white')
css += scoped((ud / 'assets/style-black.css').read_text(), 'black')


def icon(name):
    return 'data:image/png;base64,' + base64.b64encode((ud / 'icons' / name).read_bytes()).decode()


def orb(on, dev, name):
    tip = 'Click to spin down device' if on else 'Click to spin up device'
    color = 'green-orb' if on else 'grey-orb'
    return (f"<td><a style='cursor:pointer' class='exec info' onclick='spinDownDisk(\"{dev}\")'>"
            f"<i id='disk_orb-{dev}' class='fa fa-circle {color} orb'></i><span>{tip}</span></a>"
            f"<a href='/Main/Device?name={dev}'>{name}</a></td>")


def serial(dev, text, ssd=True):
    ic = 'icon-nvme' if ssd else 'fa fa-hdd-o'
    return (f"<td><a class='info' href=\"#\" onclick=\"openTerminal('disklog', '{dev}')\"><i class='{ic} icon partition-log'></i>"
            f"<span>Disk Log Information</span></a><span title ='Click to view/hide partitions and mount points'class='exec toggle-hdd' hdd='{dev}'>"
            f"<i class='fa fa-minus-square fa-append'></i></span>{text}</td>")


def button(dev, text, disabled=False, role='mount'):
    return f"<td class='mount'><button device='/dev/{dev}' class='mount' context='disk' role='{role}' {'disabled' if disabled else ''}><i class=''></i>{text}</button></td>"


def gears(title='Disk Settings'):
    return f"<td><a class='info' href='/Main/DeviceSettings?s=x'><i class='fa fa-gears'></i><span class='help-title'>{title}</span></a></td>"


def usage(used, free, pct):
    return (f"<td><div class='usage-disk'><span style='margin:0;width:{pct}%' class='greenbar'></span><span>{used}</span></div></td>"
            f"<td><div class='usage-disk'><span style='margin:0;width:{100 - pct}%' class='greenbar'></span><span>{free}</span></div></td>")


def part(dev, num, mountpoint, fs, size, mounted=False, used=None):
    check = "<a class='exec info' onclick='openWindowFsck()'><i class='fa fa-check partition-hdd'></i><span>File System Check</span></a>"
    if mounted:
        point = (f"<span>{check}{num}<i class='fa fa-flash partition-script'></i><i class='fa fa-align-left partition-log' disabled></i>"
                 f"<a class='exec underline-icon' title='Browse Disk Share' href='/Main/Browse?dir=/mnt/disks/{mountpoint}'><i class='fa fa-external-link'></i> {mountpoint}</a></span>")
    else:
        point = (f"<span>{check}{num}<i class='fa fa-align-left partition-log' disabled></i>"
                 f"<a class='exec underline-icon' title='Change Disk Mount Point' onclick='change_mountpoint()'><i class='fa fa-pencil'></i> {mountpoint}</a></span>")
    rest = usage(*used) if used else '<td></td><td></td>'
    return (f"<tr class='toggle-parts toggle-{dev}' name='toggle-{dev}' ><td></td><td>{point}</td><td></td><td></td><td></td><td></td>"
            f"{gears('Partition Settings')}<td>{fs}</td><td>{size}</td>{rest}</tr>")


disks = ''.join([
    "<tr class='toggle-disk'>" + orb(True, 'sdg', 'Dev 1') + serial('sdg', 'PNY_CS900_120GB_SSD_PNY40200023580102B36 (sdg)')
    + button('sdg', 'Monter', disabled=True) + "<td>33&#8201;&#176;C</td><td>0.0 o/s</td><td>0.0 o/s</td>" + gears()
    + "<td></td><td>120 Go</td><td></td><td></td></tr>",
    "<tr>" + part('sdg', 1, 'PNY40200023580102B36', '', '0 o') + "</tr>",
    "<tr class='toggle-disk'>" + orb(True, 'sdd', 'Dev 2') + serial('sdd', 'Samsung_SSD_850_EVO_250GB_S21PNXBGA81271Y (sdd)')
    + button('sdd', 'Monter') + "<td>40&#8201;&#176;C</td><td>0.0 o/s</td><td>0.0 o/s</td>" + gears()
    + "<td>btrfs</td><td>250 Go</td><td></td><td></td></tr>",
    "<tr>" + part('sdd', 1, 'S21PNXBGA81271Y', 'btrfs', '0 o') + "</tr>",
    "<tr class='toggle-disk'>" + orb(True, 'sdh', 'Dev 3') + serial('sdh', 'SanDisk_Extreme_55AE_32343133464E3430 (sdh)', ssd=False)
    + button('sdh', 'Démonter', role='umount') + "<td>*</td><td>12.4 Ko/s</td><td>0.0 o/s</td>" + gears()
    + "<td>exfat</td><td>1 To</td>" + usage('412 Go', '588 Go', 41) + "</tr>",
    "<tr>" + part('sdh', 1, 'Extreme_SSD', 'exfat', '1 To', mounted=True, used=('412 Go', '588 Go', 41)) + "</tr>",
])

historical = ''.join(
    f"<tr><td><a class='info'><i class='fa fa-minus-circle grey-orb orb'></i><span>Historical Device is offline</span></a>{dev}</td>"
    f"<td>{ser}<td><td></td><td><a style='color:#CC0000;font-weight:bold;cursor:pointer;' class='exec info' onclick='remove_disk_config()'>"
    f"<i class='fa fa-remove' disabled></i><span>Remove Device Configuration</span></a></td>"
    f"<td><a class='info' href='/Main/DeviceSettings?s=x'><i class='fa fa-gears'></i><span>Historical Device Settings and Script</span></a></td>"
    "<td></td><td></td><td></td><td></td><td></td></tr>"
    for dev, ser in [
        ('dev1', 'Samsung_SSD_860_EVO_250GB_S3YJNX0N712603Z'),
        ('dev1', 'ST4000NE001-2MA101_WS2540RP'),
        ('dev1', 'ST4000VN006-3CW104_ZW603YHV'),
        ('dev1', 'WDC_WD40EFAX-68JH4N0_WD-WX42D10FC4S0'),
        ('dev4', 'PNY_CS3030_250GB_SSD_PNY46200030930109AC6 (PNY46200030930109AC6)'),
        ('dev6', 'WDC_WD40EFAX-68JH4N0_WD-WX42D10FCYKP'),
        ('dev8', 'ST4000VN006-3CW104_ZW602T6C'),
    ])


def switch(name, label, on=True):
    return (f"<div class='right ud ud_titleFix'><a title=\"Show/Hide\"></a><input type=\"checkbox\" name='{name}' class=\"{name}\" style=\"display:none\"{' checked' if on else ''}>"
            f"<span class=\"switch-button-label off\" style=\"display:none\">{label}</span><div class=\"switch-button-background{' checked' if on else ''}\" style=\"width: 25px; height: 11px;\">"
            f"<div class=\"switch-button-button\" style=\"width: 12px; height: 11px; left: {13 if on else -1}px;\"></div></div>"
            f"<span class=\"switch-button-label on\">{label}</span><div style=\"clear: left;\"></div></div>")


head = '<td>Device</td><td>Identification</td><td></td><td>Temp.</td><td>Reads</td><td>Writes</td><td>Settings</td><td>FS</td><td>Size</td><td>Used</td><td>Free</td>'
head_fr = '<td>Disque</td><td>Identification</td><td></td><td>Température.</td><td>Lectures</td><td>Écritures</td><td>Réglages</td><td>FS</td><td>Taille</td><td>Utilisé</td><td>Libre</td>'

html = f"""page: Main
active: Main
---
<!-- Generated by test/tools/ud-main.py: Unassigned Devices 2026.10.12 (github.com/unraid/unassigned.devices)
     on the Main page, with UD's own stylesheets. -->
<div id="displaybox">
<div class="content">
<div class="title"><span class="left"><i class="fa fa-hdd-o title"></i>Périphériques de l'Array</span><span class="right"></span></div>
<div class="TableContainer">
<table class="disk_status wide">
<thead><tr><td>Disque</td><td>Identification</td><td>Température</td><td>Lectures</td><td>Écritures</td><td>Erreurs</td><td>FS</td><td>Taille</td><td>Utilisé</td><td>Libre</td></tr></thead>
<tbody>
<tr><td><i class="fa fa-circle orb green-orb"></i> <a href="#">Parité</a></td><td>WDC_WD180EDGZ - 2VH7Y4AL (sdb)</td><td>34&#8201;&#176;C</td><td>1 204</td><td>8 312</td><td>0</td><td></td><td>18 To</td><td></td><td></td></tr>
<tr><td><i class="fa fa-circle orb green-orb"></i> <a href="#">Disque 1</a></td><td>WDC_WD180EDGZ - 3FJ8K2RT (sdc)</td><td>36&#8201;&#176;C</td><td>9 881</td><td>2 004</td><td>0</td><td>xfs</td><td>18 To</td><td><div class="usage-disk"><span style="width:62%" class="greenbar"></span><span>11,2 To</span></div></td><td><div class="usage-disk"><span style="width:38%" class="greenbar"></span><span>6,8 To</span></div></td></tr>
<tr class="tr_last"><td>Array de 2 périphériques</td><td></td><td></td><td>11 085</td><td>10 316</td><td>0</td><td></td><td>18 To</td><td>11,2 To</td><td>6,8 To</td></tr>
</tbody>
</table>
</div>

<style>
{css}
</style>
<div class='pluginUpdate'></div>

<div class='title ud'>
  <div class='left leftTitleUD'>Disques non assignés/Partages distants/Historical Unassigned Devices</div>
  <div class='titleRight rightTitleUD'>
    <div class='right ud ud_titleFix'><a class='info'  href="/Settings/UnassignedDevicesSettings"><i class="fa fa-gear"></i><span class='help-content'>Unassigned Devices Settings</span></a></div>
    <div class='right ud ud_titleFix'><a class='info' onclick="rescan_disks()"><i class="fa fa-refresh"></i><span class='help-content'>Refresh Disks and Configuration</span></a></div>
    {switch('historical-switch', 'Historical')}
    {switch('shares-switch', 'Shares')}
    {switch('disks-switch', 'Disks')}
  </div>
</div>

<div class='show-disks'>
	<div class='title shift'>
		<span class='left'><img src='{icon('disk.png')}' class='icon'>Unassigned Disk Devices</span>
	</div>

	<table id='usb_devices_list' class='usb_mounts'>
		<thead><tr>{head_fr}</tr></thead>
		<tbody id="disk-table-body">{disks}</tbody>
	</table>
	<div class='show-shares'>
		<br><br>
	</div>
</div>

<div class='show-shares'>
	<div class='title shift'>
		<span class='left'><img src='{icon('smbsettings.png')}' class='icon'>SMB Shares&nbsp;|&nbsp;<img src='{icon('nfssettings.png')}' class='icon'>NFS Shares&nbsp;|&nbsp;<img src='{icon('iso.png')}' class='icon' style='width:16px;'>ISO File Shares</span>
	</div>

	<table class='samba_mounts'>
		<thead>
		<tr><td>Share Type</td><td>Source</td><td>Mount Point</td><td></td><td>Supprimer</td><td></td><td>Réglages</td><td></td><td>Taille</td><td>Utilisé</td><td>Libre</td></tr>
		</thead>
		<tbody id="remotes-table-body"><tr><td colspan='11' style='text-align:center;'>Aucun partage SMB distant/Partages NFS ou de fichier ISO configuré.</td></tr></tbody>
	</table>
	<div id='remotes-buttons'>
		<button id="addSambaShare" onclick='add_samba_share()'>Add Remote SMB/NFS Share</button>
		<button id="addIsoShare" onclick='add_iso_share()'>Add ISO File Share</button>
		<button id="addRootShareBtn" onclick='add_root_share()'>Add Root Share</button>
	</div>
</div>

<div class='show-disks'>
	<div class='show-historical'>
		<br><br>
		<div class='title shift'>
			<span class='left'><img src='{icon('historical.png')}' class='icon'>Historical Unassigned Devices</span>
		</div>

		<table class='usb_absent'>
			<thead>
			<tr><td>Disque</td><td>Serial Number (Mount Point)</td><td></td><td></td><td>Supprimer</td><td>Réglages</td><td></td><td></td><td></td><td></td><td></td></tr>
			</thead>
			<tbody id="historical-table-body">{historical}</tbody>
		</table>
	</div>
</div>

<div class="title"><span class="left"><i class="fa fa-snowflake-o title"></i>Fonctionnement de l'Array</span></div>
</div>
</div>
"""
out = Path(__file__).resolve().parent.parent / 'pages/main-ud.html'
out.write_text(html)
print('wrote', out)
