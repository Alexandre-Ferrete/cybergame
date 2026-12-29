sed -i -E 's#name="(livre|guiada|noturna)"#name="visita" value="\1"#; s#<p>Tipo de visita</p>#<fieldset><legend>Tipo de visita</legend>#; s#(Firmino</label>)#\1</fieldset>#' ~/site/index.html
