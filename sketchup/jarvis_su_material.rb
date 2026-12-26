# JARVIS: хэрэглэгчийн SketchUp загварт материал өгөх (Enscape эдгээрийг шууд ашиглана) ба Blender-д экспорт.
# JARVIS-ийн тогтмол код (AI бичээгүй). Ruby 2.2+ / SketchUp 2017+.
#   survey(out)  - загварт юу байгааг (материал, group, tag) уншина. Загварыг ӨӨРЧЛӨХГҮЙ.
#   apply(plan, out) - нөөц хуулбар хадгалаад, нэг undo алхмаар материал онооно (Ctrl+Z нэг дарахад буцна).
#   export_obj(dir) - харагдаж буй загварыг OBJ+MTL+камер болгон гаргана (Blender рендерт). Загварыг ӨӨРЧЛӨХГҮЙ.
require 'json'

module JarvisMat
  IN2M = 0.0254

  def self.write(out, data)
    File.open(out + '.tmp', 'w:UTF-8') { |f| f.write(JSON.generate(data)) }
    File.delete(out) if File.exist?(out)
    File.rename(out + '.tmp', out)
  end

  def self.visible?(e)
    return false if e.respond_to?(:hidden?) && e.hidden?
    return false if e.respond_to?(:layer) && e.layer && !e.layer.visible?
    true
  end

  def self.color_of(m)
    return nil if m.nil?
    c = m.color
    [c.red, c.green, c.blue]
  end

  # Хэрэглэгч V-Ray (Cosmos) эсвэл Enscape-ийн сангаас өгсөн, өөрөө тохируулсан материал уу. V-Ray 6 энгийн материал бүрд
  # "_HostMaterial" тэмдэг тавьдаг тул түүнийг тооцохгүй.
  def self.library?(m)
    return false if m.attribute_dictionaries.nil?
    cls = m.get_attribute('VRayInfo', 'class')
    return true if cls && !cls.to_s.empty? && cls.to_s != '_HostMaterial'
    m.attribute_dictionaries.any? { |d| d.name =~ /enscape/i }
  end

  # Бүх entities (загвар + бүх definition) нэг удаа
  def self.all_entities(model)
    list = [model.entities]
    model.definitions.each { |d| list << d.entities unless d.image? || d.instances.empty? }
    list
  end

  def self.survey(out)
    model = Sketchup.active_model
    units = {}
    add = lambda do |key, label, color, face, kind|
      u = (units[key] ||= { 'key' => key, 'label' => label, 'kind' => kind, 'color' => color, 'faces' => 0,
                            'area_m2' => 0.0, 'up' => 0, 'down' => 0, 'side' => 0, 'textured' => false })
      next if face.nil?
      u['faces'] += 1
      u['area_m2'] += face.area * IN2M * IN2M
      n = face.normal
      if n.z > 0.7 then u['up'] += 1 elsif n.z < -0.7 then u['down'] += 1 else u['side'] += 1 end
    end
    all_entities(model).each do |ents|
      ents.each do |e|
        if e.is_a?(Sketchup::Face)
          m = e.material || e.back_material
          if m
            add.call('mat:' + m.name, m.display_name, color_of(m), e, 'material')
            units['mat:' + m.name]['textured'] = true if m.texture
            units['mat:' + m.name]['library'] = true if library?(m)
          elsif ents.equal?(model.entities)
            tag = e.layer ? e.layer.name : 'Layer0'
            add.call('loose:' + tag, 'Group-гүй будаагүй гадаргуу (tag: ' + tag + ')', nil, e, 'loose')
          end
        elsif (e.is_a?(Sketchup::Group) || e.is_a?(Sketchup::ComponentInstance)) && e.material
          # Материалыг нь group дээр өгсөн (JARVIS-ийн зурсан байшин ийм): доторх будаагүй гадаргууг тэр материалд тооцно
          m = e.material
          e.definition.entities.grep(Sketchup::Face).each do |f|
            next unless f.material.nil? && f.back_material.nil?
            add.call('mat:' + m.name, m.display_name, color_of(m), f, 'material')
            units['mat:' + m.name]['textured'] = true if m.texture
            units['mat:' + m.name]['library'] = true if library?(m)
          end
        elsif e.is_a?(Sketchup::Group) || e.is_a?(Sketchup::ComponentInstance)
          d = e.definition
          painted = d.entities.grep(Sketchup::Face).count { |f| f.material.nil? && f.back_material.nil? }
          next if painted == 0
          name = e.name.to_s.empty? ? d.name : e.name
          key = 'inst:' + e.persistent_id.to_s
          u = (units[key] ||= { 'key' => key, 'label' => name, 'kind' => 'object', 'color' => nil, 'faces' => 0,
                                'area_m2' => 0.0, 'up' => 0, 'down' => 0, 'side' => 0, 'textured' => false })
          d.entities.grep(Sketchup::Face).each do |f|
            next unless f.material.nil? && f.back_material.nil?
            u['faces'] += 1
            u['area_m2'] += f.area * IN2M * IN2M
            n = f.normal
            if n.z > 0.7 then u['up'] += 1 elsif n.z < -0.7 then u['down'] += 1 else u['side'] += 1 end
          end
        end
      end
    end
    list = units.values.sort_by { |u| -u['area_m2'] }.first(60)
    list.each { |u| u['area_m2'] = u['area_m2'].round(1) }
    b = model.bounds
    write(out, { 'ok' => true, 'title' => model.title, 'path' => model.path, 'modified' => model.modified?,
                 'size_m' => [b.width * IN2M, b.height * IN2M, b.depth * IN2M].map { |v| v.round(1) },
                 'units' => list })
  end

  def self.apply(plan_path, out)
    model = Sketchup.active_model
    plan = JSON.parse(File.read(plan_path, :encoding => 'UTF-8'))
    backup = nil
    # Нэг ч удаа хадгалаагүй загварыг SketchUp хуулж өгдөггүй ("Model must be saved before copying"): Ctrl+Z л үлдэнэ
    saved = !model.path.to_s.empty?
    if saved && plan['backup_dir'] && model.respond_to?(:save_copy)
      Dir.mkdir(plan['backup_dir']) unless Dir.exist?(plan['backup_dir'])
      base = model.title.to_s.empty? ? 'untitled' : model.title.to_s.gsub(/[^\w\-]/, '_')
      backup = File.join(plan['backup_dir'], base + '_' + Time.now.strftime('%Y%m%d_%H%M%S') + '.skp')
      model.save_copy(backup)
    end
    count = 0
    model.start_operation('JARVIS: материал', true)
    begin
      mats = {}
      plan['items'].each do |it|
        name = 'JARVIS ' + it['name'].to_s
        m = model.materials[name] || model.materials.add(name)
        m.color = Sketchup::Color.new(*it['color'].map { |v| v.to_i })
        a = it['alpha'] ? it['alpha'].to_f : 1.0
        m.alpha = a
        if it['texture'] && File.exist?(it['texture'])
          m.texture = it['texture']
          m.texture.size = [it['tex_w_m'].to_f / IN2M, it['tex_h_m'].to_f / IN2M] if m.texture
        end
        mats[it['key']] = m
      end
      inst = {}
      mats.each_key { |k| inst[k[5..-1].to_i] = mats[k] if k.start_with?('inst:') }
      all_entities(model).each do |ents|
        top = ents.equal?(model.entities)
        ents.to_a.each do |e|
          if e.is_a?(Sketchup::Face)
            fm, bm = e.material, e.back_material
            if fm && (n = mats['mat:' + fm.name])
              e.material = n
              count += 1
            elsif fm.nil? && bm && mats['mat:' + bm.name]
              e.material = mats['mat:' + bm.name]
              count += 1
            elsif fm.nil? && bm.nil? && top
              n = mats['loose:' + (e.layer ? e.layer.name : 'Layer0')]
              if n
                e.material = n
                count += 1
              end
            end
            e.back_material = e.material if bm && fm && bm == fm && mats['mat:' + bm.name]
          elsif e.is_a?(Sketchup::Group) || e.is_a?(Sketchup::ComponentInstance)
            if e.material && (n = mats['mat:' + e.material.name])
              e.material = n
              count += 1
            elsif e.material.nil? && (n = inst[e.persistent_id])
              e.material = n
              count += 1
            end
          end
        end
      end
      model.commit_operation
    rescue Exception => ex
      model.abort_operation
      raise ex
    end
    write(out, { 'ok' => true, 'changed' => count, 'backup' => backup })
  end

  # ---------- Blender-т экспорт ----------
  def self.export_obj(dir)
    model = Sketchup.active_model
    Dir.mkdir(dir) unless Dir.exist?(dir)
    tw = Sketchup.create_texture_writer
    mtl = {}
    vcount = 0
    tcount = 0
    faces = 0
    obj = File.open(File.join(dir, 'model.obj'), 'w:UTF-8')
    obj.write("mtllib model.mtl\n")
    mname = lambda do |m|
      return 'jarvis_default' if m.nil?
      key = 'm' + mtl.size.to_s
      mtl.each { |k, v| return k if v[:m] == m }
      mtl[key] = { :m => m }
      key
    end
    walk = lambda do |ents, tr, inherited|
      ents.each do |e|
        next unless visible?(e)
        if e.is_a?(Sketchup::Face)
          m = e.material || e.back_material
          own = !m.nil?
          m ||= inherited
          use_tex = own && e.material && e.material.texture && true
          mesh = e.mesh(0)
          handle = use_tex ? tw.load(e, true) : nil
          uvh = use_tex ? e.get_UVHelper(true, false, tw) : nil
          key = mname.call(m)
          mtl[key][:handle] = handle if handle && key != 'jarvis_default'
          obj.write("usemtl #{key}\n")
          base = vcount
          mesh.points.each do |p|
            q = tr * p
            obj.write(format("v %.4f %.4f %.4f\n", q.x * IN2M, q.y * IN2M, q.z * IN2M))
            vcount += 1
            if uvh
              uv = uvh.get_front_UVQ(p)
              obj.write(format("vt %.5f %.5f\n", uv.x / uv.z, uv.y / uv.z))
              tcount += 1
            end
          end
          tbase = tcount - (uvh ? mesh.points.length : 0)
          mesh.polygons.each do |poly|
            idx = poly.map { |i| i.abs }
            if uvh
              obj.write('f ' + idx.map { |i| "#{base + i}/#{tbase + i}" }.join(' ') + "\n")
            else
              obj.write('f ' + idx.map { |i| (base + i).to_s }.join(' ') + "\n")
            end
          end
          faces += 1
        elsif e.is_a?(Sketchup::Group) || e.is_a?(Sketchup::ComponentInstance)
          walk.call(e.definition.entities, tr * e.transformation, e.material || inherited)
        end
      end
    end
    walk.call(model.entities, Geom::Transformation.new, nil)
    obj.close
    tw.write_all(dir, false) if tw.count > 0
    File.open(File.join(dir, 'model.mtl'), 'w:UTF-8') do |f|
      f.write("newmtl jarvis_default\nKd 0.8 0.8 0.78\nd 1\n")
      mtl.each do |k, v|
        m = v[:m]
        c = m.color
        f.write("newmtl #{k}\n# #{m.display_name.to_s.gsub(/[\r\n]/, ' ')}\n")
        f.write(format("Kd %.3f %.3f %.3f\nd %.3f\n", c.red / 255.0, c.green / 255.0, c.blue / 255.0, m.alpha))
        f.write("map_Kd #{File.basename(tw.filename(v[:handle]))}\n") if v[:handle]
      end
    end
    names = {}
    mtl.each { |k, v| names[k] = v[:m].display_name.to_s }
    cam = model.active_view.camera
    sun = nil
    begin
      si = model.shadow_info
      d = si['SunDirection']
      sun = [d.x, d.y, d.z] if d
    rescue Exception
      sun = nil
    end
    view = model.active_view
    write(File.join(dir, 'view.json'), {
      'eye' => cam.eye.to_a.map { |v| v * IN2M }, 'target' => cam.target.to_a.map { |v| v * IN2M },
      'up' => cam.up.to_a, 'perspective' => cam.perspective?,
      'fov' => (cam.perspective? ? cam.fov : nil),
      'fov_is_height' => (cam.respond_to?(:fov_is_height?) ? cam.fov_is_height? : true),
      'aspect' => view.vpwidth.to_f / [view.vpheight, 1].max, 'sun' => sun, 'materials' => names,
      'faces' => faces, 'title' => model.title })
  end
end
