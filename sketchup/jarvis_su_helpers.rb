# JARVIS SketchUp туслах сан (SketchUp 2017+ / Ruby 2.2+). Бүх хэмжээ МЕТРЭЭР.
# JARVIS үүсгэсэн бүх зүйл тусдаа group дотор орно; хэрэглэгчийн байгаа загварт хүрэхгүй.
module JarvisSU
  @ox = 0.0

  # Байгаа загварын баруун талд 3 метр зайтай байрлуулна (давхцахгүй)
  def self.prepare(model)
    ents = model.entities.to_a
    if ents.empty? || !model.bounds.valid?
      @ox = 0.0
    else
      @ox = model.bounds.max.x.to_m + 3.0
    end
  end

  def self.offset
    @ox
  end

  def self.set_offset(v)
    @ox = v.to_f
  end

  # Үе шаттай зурахад өмнөх шатны group-ийг олно
  def self.find_job(model, job)
    model.entities.to_a.find { |e| e.is_a?(Sketchup::Group) && e.get_attribute('jarvis', 'id') == job }
  end

  # Урд, баруун дээд талаас нь 3D-ээр харуулна: босож байгаа нь дэлгэцэнд харагдана
  def self.look(model, group)
    c = group.bounds.center
    eye = c.offset(Geom::Vector3d.new(0.6, -1.0, 0.8), [group.bounds.diagonal * 1.6, 1.m].max)
    model.active_view.camera = Sketchup::Camera.new(eye, c, Geom::Vector3d.new(0, 0, 1))
    model.active_view.zoom(group)
  rescue StandardError
    model.active_view.zoom_extents
  end

  def self.pt(x, y, z)
    Geom::Point3d.new((x + @ox).m, y.m, z.m)
  end

  def self.mat(model, name, rgb, alpha = nil)
    m = model.materials[name] || model.materials.add(name)
    m.color = Sketchup::Color.new(*rgb)
    m.alpha = alpha if alpha
    m
  end

  def self.new_group(model, name)
    g = model.entities.add_group
    g.name = name
    g
  end

  def self.face_up(ents, pts)
    f = ents.add_face(pts)
    f.reverse! if f.normal.z < 0
    f
  end

  # Тэгш өнцөгт хайрцаг: (x, y, z) булангаас w (X), d (Y), h (Z)
  def self.box(ents, x, y, z, w, d, h, material = nil, name = nil)
    g = ents.add_group
    g.name = name if name
    f = face_up(g.entities, [pt(x, y, z), pt(x + w, y, z), pt(x + w, y + d, z), pt(x, y + d, z)])
    f.pushpull(h.m)
    g.material = material if material
    g
  end

  # Босоо хавтан (хана, аркын дээд хэсэг): outline, holes нь [x, y, z] цэгүүд; (vx, vy) чиглэлд t метр зузаална
  def self.sheet(ents, outline, holes, vx, vy, t, material = nil, name = nil)
    g = ents.add_group
    g.name = name if name
    e = g.entities
    f = e.add_face(outline.map { |p| pt(*p) })
    holes.each do |h|
      cut = e.add_face(h.map { |p| pt(*p) })
      cut.erase! if cut
    end
    f = e.to_a.select { |q| q.is_a?(Sketchup::Face) }.max_by { |q| q.area } unless f.valid?
    f.pushpull(f.normal.x * vx + f.normal.y * vy > 0 ? t.m : -t.m)
    g.material = material if material
    g
  end

  # Цилиндр (багана, хоолой): төв (cx, cy), доод z, радиус r, өндөр h
  def self.cylinder(ents, cx, cy, z, r, h, material = nil, segments = 24)
    g = ents.add_group
    edges = g.entities.add_circle(pt(cx, cy, z), Geom::Vector3d.new(0, 0, 1), r.m, segments)
    f = g.entities.add_face(edges)
    f.reverse! if f.normal.z < 0
    f.pushpull(h.m)
    g.material = material if material
    g
  end

  # Дугуй хавтгай (ширээ, суурь)
  def self.disk(ents, cx, cy, z, r, material = nil)
    g = ents.add_group
    edges = g.entities.add_circle(pt(cx, cy, z), Geom::Vector3d.new(0, 0, 1), r.m, 32)
    g.entities.add_face(edges)
    g.material = material if material
    g
  end

  # Хоёр талдаа налуу дээвэр: ханын дээд талын тэгш өнцөгт (x, y, z, w, d), нурууны өндөр rh, саравч o
  # along: :x бол нуруу X тэнхлэгийн дагуу, :y бол Y-ийн дагуу. gable_mat: хоёр үзүүрийн гурвалжин ханын материал
  def self.gable_roof(ents, x, y, z, w, d, rh, material = nil, o = 0.4, along = :x, gable_mat = nil)
    g = ents.add_group
    roof = g.entities.add_group
    gab = g.entities.add_group
    e, t = roof.entities, gab.entities
    x0, x1, y0, y1 = x - o, x + w + o, y - o, y + d + o
    if along == :x
      ym = y + d / 2.0
      e.add_face(pt(x0, y0, z), pt(x1, y0, z), pt(x1, ym, z + rh), pt(x0, ym, z + rh))
      e.add_face(pt(x0, y1, z), pt(x0, ym, z + rh), pt(x1, ym, z + rh), pt(x1, y1, z))
      t.add_face(pt(x, y, z), pt(x, ym, z + rh), pt(x, y + d, z))
      t.add_face(pt(x + w, y, z), pt(x + w, y + d, z), pt(x + w, ym, z + rh))
    else
      xm = x + w / 2.0
      e.add_face(pt(x0, y0, z), pt(xm, y0, z + rh), pt(xm, y1, z + rh), pt(x0, y1, z))
      e.add_face(pt(x1, y0, z), pt(x1, y1, z), pt(xm, y1, z + rh), pt(xm, y0, z + rh))
      t.add_face(pt(x, y, z), pt(x + w, y, z), pt(xm, y, z + rh))
      t.add_face(pt(x, y + d, z), pt(xm, y + d, z + rh), pt(x + w, y + d, z))
    end
    roof.material = material if material
    gab.material = gable_mat || material
    g
  end

  # Дөрвөн талдаа налуу (майхан) дээвэр
  def self.hip_roof(ents, x, y, z, w, d, rh, material = nil, o = 0.4)
    g = ents.add_group
    e = g.entities
    x0, x1, y0, y1 = x - o, x + w + o, y - o, y + d + o
    inset = [w, d].min / 2.0
    if w >= d
      a, b = pt(x0 + inset, y + d / 2.0, z + rh), pt(x1 - inset, y + d / 2.0, z + rh)
      e.add_face(pt(x0, y0, z), pt(x1, y0, z), b, a)
      e.add_face(pt(x1, y1, z), pt(x0, y1, z), a, b)
      e.add_face(pt(x0, y0, z), a, pt(x0, y1, z))
      e.add_face(pt(x1, y0, z), pt(x1, y1, z), b)
    else
      a, b = pt(x + w / 2.0, y0 + inset, z + rh), pt(x + w / 2.0, y1 - inset, z + rh)
      e.add_face(pt(x0, y0, z), pt(x0, y1, z), b, a)
      e.add_face(pt(x1, y1, z), pt(x1, y0, z), a, b)
      e.add_face(pt(x0, y0, z), pt(x1, y0, z), a)
      e.add_face(pt(x1, y1, z), pt(x0, y1, z), b)
    end
    e.add_face(pt(x0, y0, z), pt(x1, y0, z), pt(x1, y1, z), pt(x0, y1, z))
    g.material = material if material
    g
  end

  # Хавтгай дээвэр + хашлага
  def self.flat_roof(ents, x, y, z, w, d, material = nil, parapet = 0.6)
    g = ents.add_group
    box(g.entities, x - 0.1, y - 0.1, z, w + 0.2, d + 0.2, 0.25, material)
    if parapet > 0
      t = 0.2
      box(g.entities, x - 0.1, y - 0.1, z + 0.25, w + 0.2, t, parapet, material)
      box(g.entities, x - 0.1, y + d + 0.1 - t, z + 0.25, w + 0.2, t, parapet, material)
      box(g.entities, x - 0.1, y - 0.1, z + 0.25, t, d + 0.2, parapet, material)
      box(g.entities, x + w + 0.1 - t, y - 0.1, z + 0.25, t, d + 0.2, parapet, material)
    end
    g
  end

  # Цонх/хаалга: ханын гадна талд наалдсан хүрээ + шил. side: :front (y мин), :back, :left (x мин), :right
  def self.opening(ents, side, wall_x, wall_y, wall_w, wall_d, pos, z, ow, oh, glass, frame)
    g = ents.add_group
    e = g.entities
    t = 0.06
    case side
    when :front then box(e, wall_x + pos, wall_y - t, z, ow, t, oh, frame); box(e, wall_x + pos + 0.06, wall_y - t - 0.01, z + 0.06, ow - 0.12, 0.01, oh - 0.12, glass)
    when :back  then box(e, wall_x + pos, wall_y + wall_d, z, ow, t, oh, frame); box(e, wall_x + pos + 0.06, wall_y + wall_d + t, z + 0.06, ow - 0.12, 0.01, oh - 0.12, glass)
    when :left  then box(e, wall_x - t, wall_y + pos, z, t, ow, oh, frame); box(e, wall_x - t - 0.01, wall_y + pos + 0.06, z + 0.06, 0.01, ow - 0.12, oh - 0.12, glass)
    when :right then box(e, wall_x + wall_w, wall_y + pos, z, t, ow, oh, frame); box(e, wall_x + wall_w + t, wall_y + pos + 0.06, z + 0.06, 0.01, ow - 0.12, oh - 0.12, glass)
    end
    g
  end

  def self.label(ents, text, x, y, z)
    ents.add_text(text, pt(x, y, z))
  end
end
