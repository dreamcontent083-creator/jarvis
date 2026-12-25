# JARVIS: SketchUp дотор V-Ray-ээр рендер эхлүүлэх, явц, үр дүнг JARVIS-д мэдээлэх.
# Зөвхөн V-Ray-тэй хамт ирдэг албан ёсны "V-Ray for SketchUp Ruby API"-г ашиглана
# (Extensions > V-Ray > Help > API Documentation: VRay::Command, VRay::Context, VRay::VRayRenderer).
# Загварыг ӨӨРЧЛӨХГҮЙ, V-Ray-ийн сангийн агуулгыг хуулж гаргахгүй. Нэг удаагийн хүсэлтэд нэг рендер.
require 'json'

module JarvisVRay
  BUSY = [:preparing, :rendering, :renderingPaused, :renderingAwaitingChanges].freeze
  DONE = [:idleDone, :idleFrameDone].freeze
  FAILED = [:fatalError, :idleError].freeze
  START_LIMIT = 180 # секунд: үүнээс хойш эхлээгүй бол алдаа (лиценз, цонх гарсан г.м.)

  def self.write(out, data)
    File.open(out + '.tmp', 'w:UTF-8') { |f| f.write(JSON.generate(data)) }
    File.delete(out) if File.exist?(out)
    File.rename(out + '.tmp', out)
  end

  # V-Ray 6-аас өмнөх хувилбарт энэ API байхгүй байж болно
  def self.api?
    defined?(::VRay::Command) && ::VRay::Command.respond_to?(:render_production) &&
      defined?(::VRay::Context) && ::VRay::Context.respond_to?(:active) ? true : false
  end

  def self.vray?
    defined?(::VRay) ? true : false
  end

  def self.check(out)
    model = Sketchup.active_model
    write(out, { 'ok' => true, 'vray' => vray?, 'api' => api?, 'empty' => empty?(model),
                 'busy' => @timer ? true : false })
  end

  # Хоосон, эсвэл зөвхөн SketchUp-ийн загвар (template)-ын хүний дүрстэй
  def self.empty?(model)
    e = model.entities
    e.length == 0 || (e.length == 1 && e[0].is_a?(Sketchup::ComponentInstance))
  end

  # ---------- SketchUp-ийн цэсийн мөрийг нэрээр нь дарах (хэрэглэгч өөрөө дарсантай адил) ----------
  # Ж: ['Enscape', 'Start Enscape'], ['V-Ray', 'Chaos Cosmos']. Зөвхөн Windows.
  def self.menu(out, path)
    require 'fiddle/import'
    unless defined?(@u32) && @u32
      lib = Fiddle.dlopen('user32')
      v, l, i = Fiddle::TYPE_VOIDP, Fiddle::TYPE_LONG_LONG, Fiddle::TYPE_INT
      @u32 = {
        :find => Fiddle::Function.new(lib['FindWindowExW'], [v, v, v, v], v),
        :pid => Fiddle::Function.new(lib['GetWindowThreadProcessId'], [v, v], i),
        :visible => Fiddle::Function.new(lib['IsWindowVisible'], [v], i),
        :menu => Fiddle::Function.new(lib['GetMenu'], [v], v),
        :count => Fiddle::Function.new(lib['GetMenuItemCount'], [v], i),
        :text => Fiddle::Function.new(lib['GetMenuStringW'], [v, i, v, i, i], i),
        :sub => Fiddle::Function.new(lib['GetSubMenu'], [v, i], v),
        :id => Fiddle::Function.new(lib['GetMenuItemID'], [v, i], i),
        :post => Fiddle::Function.new(lib['PostMessageW'], [v, i, l, l], i)
      }
    end
    hwnd = 0
    bar = 0
    buf = Fiddle::Pointer.malloc(4, Fiddle::RUBY_FREE)
    loop do
      hwnd = @u32[:find].call(0, hwnd, 0, 0).to_i
      break if hwnd == 0
      @u32[:pid].call(hwnd, buf)
      next unless buf[0, 4].unpack('L')[0] == Process.pid && @u32[:visible].call(hwnd) != 0
      bar = @u32[:menu].call(hwnd).to_i
      break if bar != 0 && items(bar).length > 4
    end
    id = nil
    if hwnd != 0
      items(bar).each do |_, _, top|
        next if top == 0
        first = items(top).find { |n, _, s| s != 0 && n.casecmp(path[0]) == 0 }
        next unless first
        hit = items(first[2]).find { |n, _, _| n.casecmp(path[1]) == 0 }
        id = hit && hit[1]
        break
      end
    end
    @u32[:post].call(hwnd, 0x0111, id, 0) if id && id > 0 # WM_COMMAND
    write(out, { 'ok' => true, 'pressed' => id && id > 0 ? true : false })
  end

  def self.items(menu)
    n = @u32[:count].call(menu)
    (0...[n, 0].max).map do |i|
      b = Fiddle::Pointer.malloc(512, Fiddle::RUBY_FREE)
      len = @u32[:text].call(menu, i, b, 255, 0x400) # MF_BYPOSITION
      name = b[0, len * 2].force_encoding('UTF-16LE').encode('UTF-8').split("\t").first.to_s.delete('&').sub(/\.\.\.\z/, '')
      [name, @u32[:id].call(menu, i), @u32[:sub].call(menu, i).to_i]
    end
  end

  # Рендерийн үеийн тохиргоо. Экспорт дууссаны дараа ЗӨВХӨН рендерлэгчид өгнө: загвар, хэрэглэгчийн Asset Editor-ийн
  # тохиргоо өөрчлөгдөхгүй. Хэрэглэгч өөрөө өөрчилсөн (V-Ray-ийн анхны утгаас өөр) тохиргоог хэвээр үлдээнэ.
  class Preset
    attr_reader :notes

    def initialize(opts)
      @opts = opts
      @notes = []
    end

    def on_model_exporter_created(exporter)
      exporter.subscribe(self) if @opts
    end

    def on_model_exported(exporter)
      return unless @opts
      r = exporter.renderer
      [:size, :light, :sky, :quality, :ground].each do |step|
        begin
          send(step, r)
        rescue StandardError => e
          @notes << "#{step}: #{e.message}"
        end
      end
      @opts = nil # нэг рендерт л
    end

    def same?(a, b)
      (a.to_f - b).abs < 1e-3
    end

    def size(r)
      o = r.fetch(:SettingsOutput)
      w, h = o[:img_width], o[:img_height]
      want = @opts['width'].to_i
      return if want <= 0 || (!@opts['force_size'] && w != 800)
      nh = (h * want / w.to_f).round
      [:img_width, :bmp_width, :r_width].each { |k| o[k] = want }
      [:img_height, :bmp_height, :r_height].each { |k| o[k] = nh }
      o[:rgn_width] = want.to_f
      o[:rgn_height] = nh.to_f
    end

    def light(r)
      cam = r.fetch(:CameraPhysical)
      return unless same?(cam[:ISO], 100) && same?(cam[:f_number], 8) && same?(cam[:shutter_speed], 300)
      z = Sketchup.active_model.shadow_info['SunDirection'].z
      cam[:ISO] = 100.0 * [[0.75 / [z, 0.25].max, 1.2].max, 2.4].min # нар намхан бол гэрэлтүүлнэ
    end

    # Тэнгэрийн захын бараан зурвасыг багасгаж, үүл нэмнэ
    def sky(r)
      [['/SunLight', :SunLight], ['/Environment Sky', :TexSky]].each do |name, type|
        s = r[name]
        next unless s && s.type == type && same?(s[:blend_angle], 5.73917)
        s[:blend_angle] = 0.5
        next unless type == :SunLight && s[:sky_model] == 3 && !s[:clouds_on]
        s[:clouds_on] = true
        s[:clouds_density] = 0.35
      end
    end

    def quality(r)
      s = r.fetch(:SettingsImageSampler)
      if same?(s[:progressive_threshold], 0.04)
        s[:progressive_threshold] = 0.015
        s[:dmc_threshold] = 0.015
        s[:progressive_maxSubdivs] = 60
        s[:progressive_maxTime] = @opts['minutes'].to_f if @opts['minutes']
      end
    end

    # Хоосон саарал дэвсгэрийн оронд загварын доор цайвар газар. Загварт нэмэхгүй.
    def ground(r)
      return unless @opts['ground']
      b = Sketchup.active_model.bounds
      brdf = r.create(:BRDFVRayMtl, 'jarvis_ground_brdf')
      brdf[:diffuse] = ::VRay::AColor.new(0.42, 0.40, 0.36, 1.0)
      mtl = r.create(:MtlSingleBRDF, 'jarvis_ground_mtl')
      mtl[:brdf] = brdf
      node = r.create(:Node, 'jarvis_ground')
      mesh = r.create(:GeomStaticMesh, 'jarvis_ground_mesh')
      cx, cy, z, k = b.center.x.to_f, b.center.y.to_f, b.min.z.to_f - 0.4, 800_000.0 # инч: тал бүрт 20 км (ойр бол тэнгэрийн хаяаны бараан зурвас өргөн харагдана)
      mesh[:vertices] = [[-k, -k], [k, -k], [k, k], [-k, k]].map { |x, y| ::VRay::Vector.new(cx + x, cy + y, z) }
      mesh[:faces] = [0, 1, 2, 0, 2, 3]
      node[:geometry] = mesh
      node[:material] = mtl
      node[:transform] = ::VRay::Transform.new(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0)
    end
  end

  # Рендер эхлүүлээд шууд буцна. Явц status файлд: starting / rendering / done / stopped / error
  def self.render(status, image, opts = {})
    unless api?
      write(status, { 'state' => vray? ? 'old' : 'missing' })
      return
    end
    context = ::VRay::Context.active
    renderer = context.renderer
    if BUSY.include?(renderer.state)
      write(status, { 'state' => 'busy' })
      return
    end
    UI.stop_timer(@timer) if @timer
    write(status, { 'state' => 'starting' })
    preset = Preset.new(opts)
    context.subscribe(preset)
    started = false
    t0 = Time.now
    last = 'starting'
    @timer = UI.start_timer(1.0, true) do
      begin
        state = renderer.state
        started = true if BUSY.include?(state)
        finish = nil
        if FAILED.include?(state) && (started || Time.now - t0 > 5)
          finish = { 'state' => 'error', 'detail' => state.to_s }
        elsif started && DONE.include?(state)
          saved = save(renderer, image)
          finish = { 'state' => 'done', 'image' => saved ? image : nil, 'seconds' => (Time.now - t0).round }
        elsif started && !BUSY.include?(state)
          finish = { 'state' => 'stopped' }
        elsif !started && Time.now - t0 > START_LIMIT
          finish = { 'state' => 'error', 'detail' => 'not started' }
        end
        if finish
          context.unsubscribe(preset)
          finish['notes'] = preset.notes unless preset.notes.empty?
          UI.stop_timer(@timer)
          @timer = nil
          write(status, finish)
        elsif started && last != 'rendering'
          last = 'rendering'
          write(status, { 'state' => 'rendering' })
        end
      rescue Exception => e
        UI.stop_timer(@timer) if @timer
        @timer = nil
        write(status, { 'state' => 'error', 'detail' => "#{e.class}: #{e.message}" })
      end
    end
    ::VRay::Command.render_production(context: context)
  end

  def self.save(renderer, image)
    renderer.save_vfb_image(image, :no_alpha => true, :skip_alpha => true, :apply_color_corrections => true)
    File.exist?(image)
  end
end
